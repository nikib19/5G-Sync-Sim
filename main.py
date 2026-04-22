"""
Main entry point for the 5G synchronization simulator.
"""

from copy import deepcopy
from datetime import datetime
import argparse
import json
import logging
import os
import random
import sys
import time
from typing import Dict, Optional

import numpy as np
from tqdm import tqdm

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.parameters import DEFAULT_CONFIG
from models.clock import HighPrecisionClock, OscillatorParameters, OscillatorType
from models.network import NetworkTopology, TrafficClass
from models.ptp_protocol import PTPClock
from protocols.g8275_1 import G8275_1Profile
from protocols.g8275_2 import G8275_2Profile
from simulations.experiment_suite import get_diploma_experiments
from simulations.metrics import MetricsCollector
from simulations.scenarios import ScenarioGenerator
from utils.visualization import VisualizationEngine


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("simulation.log"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


class Sync5GSimulator:
    """Simulation runtime for one scenario."""

    def __init__(self, config: Optional[Dict] = None):
        self.config = deepcopy(config or DEFAULT_CONFIG)
        self.run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.processed_events = set()
        self.active_traffic_intensity = self.config["network"]["traffic_intensity"]
        self.next_sync_exchange_time = 0.0

        seed = self.config["simulation"].get("random_seed", 42)
        np.random.seed(seed)
        random.seed(seed)

    def setup_scenario(self, scenario_name: str, duration: Optional[int] = None):
        self.config["simulation"]["scenario"] = scenario_name
        self.scenario_generator = ScenarioGenerator()
        self.scenario_info = self.scenario_generator.generate(scenario_name)
        self.simulation_duration = duration or self.scenario_info.get(
            "duration", self.config["simulation"]["duration"]
        )

        self.run_description = f"{scenario_name}_{self.run_id}_{self.simulation_duration}s"
        self.run_output_dir = os.path.join(self.config["output"]["output_dir"], self.run_description)
        os.makedirs(self.run_output_dir, exist_ok=True)

        self.network = NetworkTopology()
        self.clocks: Dict[str, HighPrecisionClock] = {}
        self.ptp_clocks: Dict[str, PTPClock] = {}
        self.metrics_collector = MetricsCollector()
        self.visualization = VisualizationEngine(self.run_output_dir)
        self.active_traffic_intensity = self.scenario_info["network"].get(
            "traffic_intensity", self.config["network"]["traffic_intensity"]
        )

        profile_name = self.config["protocols"]["ptp_profile"]
        self.profile = G8275_1Profile() if profile_name == "G.8275.1" else G8275_2Profile()

        self._create_network_topology(self.scenario_info["topology"])
        self._create_clocks(self.scenario_info["clocks"])
        self._save_config()

    def _save_config(self):
        config_file = os.path.join(self.run_output_dir, "config.json")
        payload = {
            "run_id": self.run_id,
            "start_time": datetime.now().isoformat(),
            "simulation_duration": self.simulation_duration,
            "config": self.config,
            "scenario_info": self.scenario_info,
        }
        with open(config_file, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, default=str)

    def _create_network_topology(self, topology_config: Dict):
        for node_id, node_info in topology_config["nodes"].items():
            self.network.add_node(node_id, node_info["type"], node_info.get("location", (0, 0)))

        for link_id, link_info in topology_config["links"].items():
            self.network.add_link(link_id, link_info["src"], link_info["dst"], **link_info["params"])

    def _create_clocks(self, clocks_config: Dict):
        from config.parameters import OSCILLATOR_PARAMS

        for clock_id, clock_info in clocks_config.items():
            osc_type = OscillatorType[clock_info.get("oscillator", "OCXO")]
            osc_params_cfg = OSCILLATOR_PARAMS.get(osc_type.value, {})
            osc_params = OscillatorParameters(
                type=osc_type,
                nominal_freq=10e6,
                aging_rate=osc_params_cfg.get("aging_rate", 1e-10),
                temperature_coeff=osc_params_cfg.get("temperature_coeff", 1e-8),
                class_type=clock_info.get("class", "Class C"),
            )

            self.clocks[clock_id] = HighPrecisionClock(
                clock_id=clock_id,
                osc_params=osc_params,
                clock_class=clock_info.get("class", "Class C"),
            )

            if clock_info.get("ptp_enabled", True):
                ptp_clock = PTPClock(
                    clock_id=clock_id,
                    clock_class=248,
                    profile=self.config["protocols"]["ptp_profile"],
                )
                ptp_clock.add_port(f"{clock_id}_port", clock_info.get("ptp_role", "slave"))
                self.ptp_clocks[clock_id] = ptp_clock

    def _root_master_id(self) -> Optional[str]:
        for clock_id, ptp_clock in self.ptp_clocks.items():
            for port in ptp_clock.ports.values():
                if port.role == "master":
                    return clock_id
        return None

    def _parent_node(self, root_id: str, node_id: str) -> Optional[str]:
        path = self.network.routing_tables.get(root_id, {}).get(node_id, [])
        if len(path) < 2:
            return None
        return path[-2]

    def run_simulation(self):
        if not hasattr(self, "simulation_duration"):
            raise RuntimeError("Scenario is not configured.")

        time_step = self.config["simulation"]["time_step"]
        total_steps = int(self.simulation_duration / time_step)
        self.simulation_time = 0.0
        self.step_counter = 0
        self.start_real_time = time.time()

        with tqdm(total=total_steps, desc="Simulation", unit="step") as pbar:
            while self.simulation_time < self.simulation_duration:
                self._simulation_step()
                self.simulation_time += time_step
                self.step_counter += 1
                pbar.update(1)

        self.end_real_time = time.time()

    def _simulation_step(self):
        current_time = self.simulation_time
        self._process_scenario_events()

        if self.scenario_info["network"].get("background_traffic", True):
            self.network.generate_background_traffic(self.active_traffic_intensity)

        if current_time >= self.next_sync_exchange_time:
            self._exchange_ptp_messages(current_time)
            self.next_sync_exchange_time = current_time + self.profile.sync_interval

        for clock_id, clock in self.clocks.items():
            reference_error = None
            if clock_id in self.ptp_clocks:
                reference_error = self.ptp_clocks[clock_id].get_offset()
            clock.update(
                current_time=current_time,
                reference_error=reference_error,
                control_input=0.0,
                temperature=25.0,
            )

        if self.step_counter % 100 == 0:
            self.metrics_collector.collect(current_time, self.clocks, self.ptp_clocks, self.network)

    def _exchange_ptp_messages(self, current_time: float):
        root_id = self._root_master_id()
        if root_id is None:
            return

        for clock_id, ptp_clock in self.ptp_clocks.items():
            if clock_id == root_id:
                ptp_clock.offset_from_master = 0.0
                ptp_clock.mean_path_delay = 0.0
                continue

            parent_id = self._parent_node(root_id, clock_id)
            if parent_id is None or parent_id not in self.clocks:
                continue

            delay, _ = self.network.transmit_packet(parent_id, clock_id, packet_size=128 * 8, priority=TrafficClass.SYNC)
            if delay <= 0:
                continue

            parent_clock = self.clocks[parent_id]
            local_clock = self.clocks[clock_id]
            link = self.network.get_link(parent_id, clock_id)
            asymmetry = link.asymmetry if link else 0.0
            jitter_noise = np.random.normal(0, max(delay * 0.001, 1e-9))
            measured_offset = (local_clock.time_error - parent_clock.time_error) + asymmetry + jitter_noise

            filtered_offset = ptp_clock.offset_filter.filter(measured_offset)
            ptp_clock.offset_from_master = filtered_offset
            ptp_clock.mean_path_delay = delay / 2.0
            ptp_clock.offset_history.append(
                {
                    "timestamp": current_time,
                    "raw_offset": measured_offset,
                    "filtered_offset": filtered_offset,
                }
            )
            ptp_clock.delay_history.append(
                {
                    "timestamp": current_time,
                    "raw_delay": delay,
                    "filtered_delay": delay / 2.0,
                }
            )

    def _process_scenario_events(self):
        for index, event in enumerate(self.scenario_info.get("events", [])):
            event_time = event.get("time", 0.0)
            event_key = (index, event_time, event.get("type", ""))
            if event_key in self.processed_events:
                continue
            if self.simulation_time + self.config["simulation"]["time_step"] >= event_time:
                self._handle_event(event)
                self.processed_events.add(event_key)

    def _handle_event(self, event: Dict):
        event_type = event.get("type")
        node = event.get("node")

        if event_type in {"gnss_loss", "reference_loss", "holdover"} and node in self.clocks:
            self.clocks[node].enter_holdover()
        elif event_type == "reference_recovery" and node in self.clocks:
            self.clocks[node].exit_holdover()
        elif event_type == "congestion":
            self.active_traffic_intensity = event.get("intensity", self.active_traffic_intensity)
            for link in self.network.links.values():
                link.latency_std *= 1.25
                link.pdv_model = "PARETO"
        elif event_type == "asymmetry_change":
            factor = event.get("factor", 1.0)
            for link in self.network.links.values():
                link.asymmetry *= factor

    def analyze_results(self) -> Dict:
        metrics_summary = self.metrics_collector.get_metrics_summary()
        compliance = self.metrics_collector.get_tae_compliance(max_tae=self.profile.max_tae)
        pdv_stats = self.network.calculate_pdv_statistics()

        if self.config["output"]["save_metrics"]:
            self.metrics_collector.export_to_csv(os.path.join(self.run_output_dir, "metrics.csv"))

        results = {
            "run_id": self.run_id,
            "scenario": self.scenario_info["name"],
            "profile": self.profile.name,
            "simulation_time": self.simulation_time,
            "duration_real": self.end_real_time - self.start_real_time,
            "metrics_summary": metrics_summary,
            "compliance": compliance,
            "pdv_statistics": pdv_stats,
        }

        with open(os.path.join(self.run_output_dir, "results.json"), "w", encoding="utf-8") as handle:
            json.dump(results, handle, indent=2, default=str)

        return results

    def visualize_results(self, results: Dict):
        if not self.config["output"]["generate_plots"]:
            return
        self.visualization.plot_time_errors(self.metrics_collector.metrics, clocks_to_plot=list(self.clocks.keys()))
        self.visualization.plot_mtie_analysis(self.metrics_collector.metrics)
        self.visualization.plot_network_pdv(self.network)
        if self.config["output"]["generate_report"]:
            self.visualization.generate_report(results, self.run_id)


def run_single_scenario(args) -> Dict:
    config = deepcopy(DEFAULT_CONFIG)
    config["simulation"]["duration"] = args.duration
    config["output"]["generate_plots"] = args.visualize
    config["output"]["generate_report"] = args.visualize
    config["protocols"]["ptp_profile"] = args.profile

    simulator = Sync5GSimulator(config)
    simulator.setup_scenario(args.scenario, args.duration)
    simulator.run_simulation()
    results = simulator.analyze_results()

    if args.visualize:
        simulator.visualize_results(results)

    return results


def run_diploma_suite(visualize: bool = False) -> Dict:
    suite_id = datetime.now().strftime("diploma_suite_%Y%m%d_%H%M%S")
    suite_dir = os.path.join(DEFAULT_CONFIG["output"]["output_dir"], suite_id)
    os.makedirs(suite_dir, exist_ok=True)

    summary = {"suite_id": suite_id, "experiments": []}

    for experiment in get_diploma_experiments():
        config = deepcopy(DEFAULT_CONFIG)
        config["simulation"]["duration"] = experiment["duration"]
        config["protocols"]["ptp_profile"] = experiment.get("profile", config["protocols"]["ptp_profile"])
        config["output"]["generate_plots"] = visualize
        config["output"]["generate_report"] = visualize

        simulator = Sync5GSimulator(config)
        simulator.setup_scenario(experiment["scenario"], experiment["duration"])
        simulator.run_simulation()
        result = simulator.analyze_results()

        if visualize:
            simulator.visualize_results(result)

        summary["experiments"].append(
            {
                "id": experiment["id"],
                "title": experiment["title"],
                "scenario": experiment["scenario"],
                "profile": result["profile"],
                "run_id": result["run_id"],
                "result_path": simulator.run_output_dir,
                "compliance": result["compliance"],
            }
        )

    with open(os.path.join(suite_dir, "summary.json"), "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, default=str)

    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="5G synchronization simulator")
    parser.add_argument("--scenario", type=str, default="normal_operation")
    parser.add_argument("--duration", type=int, default=60)
    parser.add_argument("--profile", choices=["G.8275.1", "G.8275.2"], default="G.8275.1")
    parser.add_argument("--visualize", action="store_true")
    parser.add_argument("--run-diploma-suite", action="store_true")
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    os.makedirs(DEFAULT_CONFIG["output"]["output_dir"], exist_ok=True)

    if args.run_diploma_suite:
        summary = run_diploma_suite(visualize=args.visualize)
        logger.info("Diploma suite completed: %s experiments", len(summary["experiments"]))
        return

    available = ScenarioGenerator().list_available()
    if args.scenario not in available:
        raise SystemExit(f"Unknown scenario '{args.scenario}'. Available: {', '.join(available)}")

    run_single_scenario(args)


if __name__ == "__main__":
    main()
