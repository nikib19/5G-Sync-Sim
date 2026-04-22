"""
Transport network model with PDV, jitter and path asymmetry.
"""

from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple
import logging
import random

import numpy as np

logger = logging.getLogger(__name__)


class TrafficClass(Enum):
    BE = "BE"
    AF = "AF"
    EF = "EF"
    CS = "CS"
    SYNC = "SYNC"


@dataclass
class NetworkLink:
    src_node: str
    dst_node: str
    latency_mean: float = 0.001
    latency_std: float = 0.0001
    asymmetry: float = 0.0
    bandwidth: float = 1e9
    queue_size: int = 1000
    pdv_model: str = "M/M/1"

    def __post_init__(self):
        self.queue = deque(maxlen=self.queue_size)
        self.current_load = 0.0
        self.packet_count = 0
        self.delay_history: List[float] = []
        self.sync_delay_history: List[float] = []

    def _sample_jitter(self) -> float:
        if self.pdv_model == "M/M/1":
            return float(np.random.exponential(self.latency_std))
        if self.pdv_model == "M/D/1":
            return float(abs(np.random.normal(self.latency_std * 0.2, self.latency_std * 0.1)))
        if self.pdv_model == "PARETO":
            return float(min(np.random.pareto(2.5) * self.latency_std, self.latency_std * 20))
        if self.pdv_model == "NORMAL":
            return float(abs(np.random.normal(0, self.latency_std)))
        return float(abs(np.random.normal(0, self.latency_std)))

    def add_packet(self, packet_size: int, priority: TrafficClass) -> float:
        transmission_time = packet_size / self.bandwidth
        base_delay = self.latency_mean
        jitter = self._sample_jitter()

        queue_delay = 0.0
        if self.queue:
            queue_factor = len(self.queue) / self.queue_size
            queue_delay = queue_factor * self.latency_mean * 10

        total_delay = base_delay + transmission_time + jitter + queue_delay
        if priority == TrafficClass.SYNC:
            total_delay *= 0.8
            total_delay += self.asymmetry

        self.queue.append(
            {
                "size": packet_size,
                "priority": priority,
                "arrival_time": self.packet_count,
                "delay": total_delay,
            }
        )
        self.current_load = min(0.99, len(self.queue) / self.queue_size)
        self.packet_count += 1

        if len(self.delay_history) > 10000:
            self.delay_history = self.delay_history[-5000:]
        self.delay_history.append(total_delay)

        if priority == TrafficClass.SYNC:
            if len(self.sync_delay_history) > 10000:
                self.sync_delay_history = self.sync_delay_history[-5000:]
            self.sync_delay_history.append(total_delay)

        return total_delay

    def get_pdv_statistics(self) -> Dict[str, float]:
        if len(self.delay_history) < 10:
            return {}

        delays = np.array(self.delay_history[-1000:])
        return {
            "mean": float(np.mean(delays)),
            "std": float(np.std(delays)),
            "min": float(np.min(delays)),
            "max": float(np.max(delays)),
            "percentile_95": float(np.percentile(delays, 95)),
            "percentile_99": float(np.percentile(delays, 99)),
            "packet_count": len(self.delay_history),
            "jitter": float(np.std(delays)),
        }


class NetworkTopology:
    """Simplified network graph for timing packet propagation."""

    def __init__(self, topology_type: str = "hierarchical"):
        self.topology_type = topology_type
        self.nodes: Dict[str, Dict] = {}
        self.links: Dict[str, NetworkLink] = {}
        self.link_map: Dict[Tuple[str, str], NetworkLink] = {}
        self.routing_tables: Dict[str, Dict[str, List[str]]] = {}
        self.total_packets_sent = 0
        self.sync_packets_sent = 0

    def add_node(self, node_id: str, node_type: str, location: Tuple[float, float] = (0, 0)):
        self.nodes[node_id] = {
            "type": node_type,
            "location": location,
            "connected_to": [],
        }

    def add_link(self, link_id: str, src: str, dst: str, **link_params):
        link = NetworkLink(src, dst, **link_params)
        self.links[link_id] = link
        self.link_map[(src, dst)] = link
        self.link_map[(dst, src)] = link
        self.nodes[src]["connected_to"].append(dst)
        self.nodes[dst]["connected_to"].append(src)
        self._build_routing_tables()

    def _build_routing_tables(self):
        for src in self.nodes:
            self.routing_tables[src] = {}
            for dst in self.nodes:
                self.routing_tables[src][dst] = [] if src == dst else self._find_shortest_path(src, dst)

    def _find_shortest_path(self, src: str, dst: str) -> List[str]:
        if src not in self.nodes or dst not in self.nodes:
            return []

        visited = set()
        queue = [(src, [src])]
        while queue:
            current, path = queue.pop(0)
            if current == dst:
                return path
            visited.add(current)
            for neighbor in self.nodes[current]["connected_to"]:
                if neighbor not in visited and neighbor not in path:
                    queue.append((neighbor, path + [neighbor]))
        return []

    def get_link(self, node1: str, node2: str) -> Optional[NetworkLink]:
        return self.link_map.get((node1, node2))

    def transmit_packet(
        self,
        src: str,
        dst: str,
        packet_size: int,
        priority: TrafficClass = TrafficClass.BE,
    ) -> Tuple[float, List[str]]:
        if src not in self.routing_tables or dst not in self.routing_tables[src]:
            return 0.0, []

        path = self.routing_tables[src][dst]
        if not path:
            return 0.0, []

        self.total_packets_sent += 1
        if priority == TrafficClass.SYNC:
            self.sync_packets_sent += 1

        total_delay = 0.0
        for index in range(len(path) - 1):
            current = path[index]
            next_hop = path[index + 1]
            link = self.get_link(current, next_hop)
            if link is None:
                return 0.0, []
            total_delay += link.add_packet(packet_size, priority) + 1e-6

        return total_delay, path

    def generate_background_traffic(self, intensity: float = 0.7):
        if intensity <= 0 or len(self.nodes) < 2:
            return

        packet_count = int(intensity * 20)
        nodes = list(self.nodes.keys())
        priorities = [priority for priority in TrafficClass if priority != TrafficClass.SYNC]

        for _ in range(packet_count):
            src, dst = random.sample(nodes, 2)
            packet_size = random.randint(64, 1500) * 8
            priority = random.choice(priorities)
            self.transmit_packet(src, dst, packet_size, priority)

    def calculate_pdv_statistics(self) -> Dict[str, Dict[str, float]]:
        stats = {}
        for link_id, link in self.links.items():
            link_stats = link.get_pdv_statistics()
            if link_stats:
                stats[link_id] = link_stats
        return stats

    def get_link_asymmetry(self, node1: str, node2: str) -> float:
        link = self.get_link(node1, node2)
        return link.asymmetry if link else 0.0
