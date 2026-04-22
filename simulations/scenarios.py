"""
Scenario definitions for the 5G synchronization simulator.
"""

from typing import Any, Dict, List
import logging

logger = logging.getLogger(__name__)


class ScenarioGenerator:
    """Factory for diploma-oriented simulation scenarios."""

    def generate(self, scenario_name: str) -> Dict[str, Any]:
        generators = {
            "normal_operation": self._generate_normal_scenario,
            "point_to_point": self._generate_point_to_point_scenario,
            "gnss_loss": self._generate_gnss_loss_scenario,
            "network_congestion": self._generate_congestion_scenario,
            "pdv_exponential": lambda: self._generate_pdv_distribution_scenario("M/M/1"),
            "pdv_normal": lambda: self._generate_pdv_distribution_scenario("NORMAL"),
            "pdv_deterministic": lambda: self._generate_pdv_distribution_scenario("M/D/1"),
            "asymmetry_test": self._generate_asymmetry_scenario,
            "transit_chain": self._generate_transit_chain_scenario,
            "holdover_test": self._generate_holdover_scenario,
            "oscillator_quality": self._generate_oscillator_quality_scenario,
        }

        generator = generators.get(scenario_name)
        if generator is None:
            logger.warning("Unknown scenario %s, fallback to normal_operation", scenario_name)
            generator = self._generate_normal_scenario
        return generator()

    def list_available(self) -> List[str]:
        return [
            "normal_operation",
            "point_to_point",
            "gnss_loss",
            "network_congestion",
            "pdv_exponential",
            "pdv_normal",
            "pdv_deterministic",
            "asymmetry_test",
            "transit_chain",
            "holdover_test",
            "oscillator_quality",
        ]

    def _build_base_topology(self) -> Dict[str, Any]:
        return {
            "nodes": {
                "PRTC": {"type": "PRTC", "location": (0, 0)},
                "T-GM": {"type": "T-GM", "location": (0, 100)},
                "T-BC1": {"type": "T-BC", "location": (100, 100)},
                "T-BC2": {"type": "T-BC", "location": (200, 100)},
                "gNB1": {"type": "gNB", "location": (100, 200)},
                "gNB2": {"type": "gNB", "location": (200, 200)},
            },
            "links": {
                "link1": {
                    "src": "PRTC",
                    "dst": "T-GM",
                    "params": {
                        "latency_mean": 0.001,
                        "latency_std": 0.0001,
                        "asymmetry": 10e-9,
                        "pdv_model": "M/M/1",
                    },
                },
                "link2": {
                    "src": "T-GM",
                    "dst": "T-BC1",
                    "params": {
                        "latency_mean": 0.002,
                        "latency_std": 0.0002,
                        "asymmetry": 15e-9,
                        "pdv_model": "M/M/1",
                    },
                },
                "link3": {
                    "src": "T-BC1",
                    "dst": "T-BC2",
                    "params": {
                        "latency_mean": 0.003,
                        "latency_std": 0.0003,
                        "asymmetry": 20e-9,
                        "pdv_model": "M/M/1",
                    },
                },
                "link4": {
                    "src": "T-BC1",
                    "dst": "gNB1",
                    "params": {
                        "latency_mean": 0.001,
                        "latency_std": 0.0001,
                        "asymmetry": 5e-9,
                        "pdv_model": "M/M/1",
                    },
                },
                "link5": {
                    "src": "T-BC2",
                    "dst": "gNB2",
                    "params": {
                        "latency_mean": 0.001,
                        "latency_std": 0.0001,
                        "asymmetry": 5e-9,
                        "pdv_model": "M/M/1",
                    },
                },
            },
        }

    def _build_base_clocks(self) -> Dict[str, Any]:
        return {
            "PRTC": {"oscillator": "Cs", "class": "Class A", "ptp_enabled": True, "ptp_role": "master"},
            "T-GM": {"oscillator": "OCXO", "class": "Class B", "ptp_enabled": True, "ptp_role": "boundary"},
            "T-BC1": {"oscillator": "OCXO", "class": "Class C", "ptp_enabled": True, "ptp_role": "boundary"},
            "T-BC2": {"oscillator": "OCXO", "class": "Class C", "ptp_enabled": True, "ptp_role": "boundary"},
            "gNB1": {"oscillator": "TCXO", "class": "Class D", "ptp_enabled": True, "ptp_role": "slave"},
            "gNB2": {"oscillator": "TCXO", "class": "Class D", "ptp_enabled": True, "ptp_role": "slave"},
        }

    def _build_base_network(self) -> Dict[str, Any]:
        return {
            "traffic_intensity": 0.3,
            "background_traffic": True,
            "pdv_parameters": {
                "mean_pdv": 0.0001,
                "max_pdv": 0.0005,
                "distribution": "exponential",
            },
        }

    def _generate_normal_scenario(self) -> Dict[str, Any]:
        return {
            "name": "Normal network operation",
            "duration": 600,
            "topology": self._build_base_topology(),
            "clocks": self._build_base_clocks(),
            "network": self._build_base_network(),
            "events": [],
        }

    def _generate_point_to_point_scenario(self) -> Dict[str, Any]:
        return {
            "name": "Point-to-point baseline",
            "duration": 180,
            "topology": {
                "nodes": {
                    "PRTC": {"type": "PRTC", "location": (0, 0)},
                    "gNB1": {"type": "gNB", "location": (100, 0)},
                },
                "links": {
                    "link1": {
                        "src": "PRTC",
                        "dst": "gNB1",
                        "params": {
                            "latency_mean": 0.0005,
                            "latency_std": 0.00001,
                            "asymmetry": 1e-9,
                            "pdv_model": "M/D/1",
                        },
                    }
                },
            },
            "clocks": {
                "PRTC": {"oscillator": "Cs", "class": "Class A", "ptp_enabled": True, "ptp_role": "master"},
                "gNB1": {"oscillator": "OCXO", "class": "Class C", "ptp_enabled": True, "ptp_role": "slave"},
            },
            "network": {
                "traffic_intensity": 0.05,
                "background_traffic": False,
                "pdv_parameters": {
                    "mean_pdv": 0.00001,
                    "max_pdv": 0.00005,
                    "distribution": "deterministic",
                },
            },
            "events": [],
        }

    def _generate_gnss_loss_scenario(self) -> Dict[str, Any]:
        scenario = self._generate_normal_scenario()
        scenario["name"] = "GNSS loss"
        for link in scenario["topology"]["links"].values():
            link["params"]["latency_std"] = 0.0005
        scenario["network"]["traffic_intensity"] = 0.5
        scenario["network"]["pdv_parameters"] = {
            "mean_pdv": 0.0005,
            "max_pdv": 0.002,
            "distribution": "exponential",
        }
        scenario["events"] = [
            {"type": "gnss_loss", "time": 100, "duration": 300},
            {"type": "reference_loss", "node": "PRTC", "time": 100},
            {"type": "reference_recovery", "node": "PRTC", "time": 400},
        ]
        return scenario

    def _generate_congestion_scenario(self) -> Dict[str, Any]:
        scenario = self._generate_normal_scenario()
        scenario["name"] = "Network congestion"
        for link in scenario["topology"]["links"].values():
            link["params"]["latency_std"] = 0.005
            link["params"]["pdv_model"] = "PARETO"
        scenario["network"]["traffic_intensity"] = 0.9
        scenario["network"]["pdv_parameters"] = {
            "mean_pdv": 0.005,
            "max_pdv": 0.020,
            "distribution": "heavy_tail",
        }
        scenario["events"] = [
            {"type": "congestion", "time": 50, "intensity": 0.95},
            {"type": "congestion", "time": 200, "intensity": 0.98},
        ]
        return scenario

    def _generate_pdv_distribution_scenario(self, distribution: str) -> Dict[str, Any]:
        scenario = self._generate_point_to_point_scenario()
        distributions = {
            "M/M/1": ("PDV exponential", 0.0002, "exponential"),
            "NORMAL": ("PDV normal", 0.00015, "normal"),
            "M/D/1": ("PDV deterministic", 0.00008, "deterministic"),
        }
        scenario_name, latency_std, label = distributions.get(distribution, ("PDV custom", 0.0001, distribution))
        scenario["name"] = scenario_name
        scenario["duration"] = 240
        scenario["topology"]["links"]["link1"]["params"]["latency_std"] = latency_std
        scenario["topology"]["links"]["link1"]["params"]["pdv_model"] = distribution
        scenario["network"]["traffic_intensity"] = 0.35
        scenario["network"]["background_traffic"] = True
        scenario["network"]["pdv_parameters"] = {
            "mean_pdv": latency_std,
            "max_pdv": latency_std * 5,
            "distribution": label,
        }
        return scenario

    def _generate_asymmetry_scenario(self) -> Dict[str, Any]:
        scenario = self._generate_normal_scenario()
        scenario["name"] = "Path asymmetry"
        for link in scenario["topology"]["links"].values():
            link["params"]["asymmetry"] = 100e-9
            link["params"]["latency_std"] = 0.0002
        scenario["network"]["pdv_parameters"] = {
            "mean_pdv": 0.0002,
            "max_pdv": 0.001,
            "distribution": "normal",
            "asymmetry": 100e-9,
        }
        scenario["events"] = [{"type": "asymmetry_change", "time": 150, "factor": 2.0}]
        return scenario

    def _generate_transit_chain_scenario(self) -> Dict[str, Any]:
        nodes = {
            "PRTC": {"type": "PRTC", "location": (0, 0)},
            "T-GM": {"type": "T-GM", "location": (50, 0)},
            "T-BC1": {"type": "T-BC", "location": (100, 0)},
            "T-BC2": {"type": "T-BC", "location": (150, 0)},
            "T-BC3": {"type": "T-BC", "location": (200, 0)},
            "T-BC4": {"type": "T-BC", "location": (250, 0)},
            "gNB1": {"type": "gNB", "location": (300, 0)},
        }
        links = {}
        node_names = list(nodes.keys())
        for index in range(len(node_names) - 1):
            links[f"link{index + 1}"] = {
                "src": node_names[index],
                "dst": node_names[index + 1],
                "params": {
                    "latency_mean": 0.001 + 0.0002 * index,
                    "latency_std": 0.00015 + 0.00005 * index,
                    "asymmetry": (10 + 5 * index) * 1e-9,
                    "pdv_model": "M/M/1",
                },
            }
        return {
            "name": "Transit clock chain",
            "duration": 300,
            "topology": {"nodes": nodes, "links": links},
            "clocks": {
                "PRTC": {"oscillator": "Cs", "class": "Class A", "ptp_enabled": True, "ptp_role": "master"},
                "T-GM": {"oscillator": "Rb", "class": "Class B", "ptp_enabled": True, "ptp_role": "boundary"},
                "T-BC1": {"oscillator": "OCXO", "class": "Class C", "ptp_enabled": True, "ptp_role": "boundary"},
                "T-BC2": {"oscillator": "OCXO", "class": "Class C", "ptp_enabled": True, "ptp_role": "boundary"},
                "T-BC3": {"oscillator": "OCXO", "class": "Class C", "ptp_enabled": True, "ptp_role": "boundary"},
                "T-BC4": {"oscillator": "TCXO", "class": "Class D", "ptp_enabled": True, "ptp_role": "boundary"},
                "gNB1": {"oscillator": "TCXO", "class": "Class D", "ptp_enabled": True, "ptp_role": "slave"},
            },
            "network": {
                "traffic_intensity": 0.4,
                "background_traffic": True,
                "pdv_parameters": {
                    "mean_pdv": 0.00025,
                    "max_pdv": 0.0012,
                    "distribution": "exponential",
                },
            },
            "events": [],
        }

    def _generate_holdover_scenario(self) -> Dict[str, Any]:
        scenario = self._generate_normal_scenario()
        scenario["name"] = "Holdover test"
        scenario["duration"] = 300
        for link in scenario["topology"]["links"].values():
            link["params"]["latency_std"] = 0.00005
            link["params"]["asymmetry"] = 1e-9
        scenario["network"]["traffic_intensity"] = 0.1
        scenario["network"]["pdv_parameters"] = {
            "mean_pdv": 0.00005,
            "max_pdv": 0.0002,
            "distribution": "low_jitter",
        }
        scenario["events"] = [
            {"type": "reference_loss", "node": "T-GM", "time": 30},
            {"type": "reference_loss", "node": "T-BC1", "time": 60},
            {"type": "reference_recovery", "node": "T-GM", "time": 180},
        ]
        return scenario

    def _generate_oscillator_quality_scenario(self) -> Dict[str, Any]:
        scenario = self._generate_normal_scenario()
        scenario["name"] = "Oscillator quality"
        scenario["duration"] = 240
        scenario["clocks"]["T-GM"]["oscillator"] = "Rb"
        scenario["clocks"]["T-BC1"]["oscillator"] = "OCXO"
        scenario["clocks"]["T-BC2"]["oscillator"] = "TCXO"
        scenario["clocks"]["gNB1"]["oscillator"] = "TCXO"
        scenario["clocks"]["gNB2"]["oscillator"] = "MEMS"
        scenario["network"]["traffic_intensity"] = 0.25
        scenario["network"]["pdv_parameters"]["distribution"] = "mixed"
        return scenario
