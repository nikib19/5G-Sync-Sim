"""
Experiment suite definitions matching the diploma chapter.
"""

from typing import Dict, List


def get_diploma_experiments() -> List[Dict]:
    return [
        {
            "id": "baseline_point_to_point",
            "title": "Point-to-point baseline",
            "scenario": "point_to_point",
            "duration": 180,
        },
        {
            "id": "delay_distribution_exponential",
            "title": "Packet delay variation: exponential distribution",
            "scenario": "pdv_exponential",
            "duration": 240,
        },
        {
            "id": "delay_distribution_normal",
            "title": "Packet delay variation: normal distribution",
            "scenario": "pdv_normal",
            "duration": 240,
        },
        {
            "id": "delay_distribution_deterministic",
            "title": "Packet delay variation: deterministic distribution",
            "scenario": "pdv_deterministic",
            "duration": 240,
        },
        {
            "id": "path_asymmetry",
            "title": "Path asymmetry impact",
            "scenario": "asymmetry_test",
            "duration": 300,
        },
        {
            "id": "transit_chain",
            "title": "Transit clock chain error accumulation",
            "scenario": "transit_chain",
            "duration": 300,
        },
        {
            "id": "profile_g8275_1_gnss_loss",
            "title": "G.8275.1 under GNSS loss",
            "scenario": "gnss_loss",
            "duration": 420,
            "profile": "G.8275.1",
        },
        {
            "id": "profile_g8275_2_gnss_loss",
            "title": "G.8275.2 under GNSS loss",
            "scenario": "gnss_loss",
            "duration": 420,
            "profile": "G.8275.2",
        },
        {
            "id": "profile_g8275_1_congestion",
            "title": "G.8275.1 under high network load",
            "scenario": "network_congestion",
            "duration": 260,
            "profile": "G.8275.1",
        },
        {
            "id": "profile_g8275_2_congestion",
            "title": "G.8275.2 under high network load",
            "scenario": "network_congestion",
            "duration": 260,
            "profile": "G.8275.2",
        },
        {
            "id": "holdover_quality",
            "title": "Holdover quality after reference loss",
            "scenario": "holdover_test",
            "duration": 300,
        },
        {
            "id": "oscillator_quality",
            "title": "Oscillator quality impact",
            "scenario": "oscillator_quality",
            "duration": 240,
        },
    ]
