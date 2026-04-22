"""
Базовые тесты симулятора
"""
import unittest
import numpy as np
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from models.clock import HighPrecisionClock, OscillatorParameters, OscillatorType
from models.network import NetworkTopology, TrafficClass

class TestClockModel(unittest.TestCase):
    """Тесты модели часов"""
    
    def test_clock_initialization(self):
        """Тест инициализации часов"""
        params = OscillatorParameters(type=OscillatorType.OCXO)
        clock = HighPrecisionClock("test_clock", params, "Class B")
        
        self.assertEqual(clock.clock_id, "test_clock")
        self.assertEqual(clock.clock_class, "Class B")
        self.assertIsInstance(clock.time_error, float)
        
    def test_clock_update(self):
        """Тест обновления часов"""
        params = OscillatorParameters(type=OscillatorType.TCXO)
        clock = HighPrecisionClock("test_clock", params, "Class C")
        
        # Обновление без референса
        error1 = clock.update(0.0)
        error2 = clock.update(1.0, reference_error=0.001)
        
        self.assertIsInstance(error1, float)
        self.assertIsInstance(error2, float)
        
    def test_tae_calculation(self):
        """Тест расчета TAE"""
        params = OscillatorParameters(type=OscillatorType.OCXO)
        clock = HighPrecisionClock("test_clock", params, "Class B")
        
        clock.time_error = 1e-6  # 1 мкс
        tae = clock.get_tae()
        
        self.assertAlmostEqual(tae, 1e-6, places=12)

class TestNetworkModel(unittest.TestCase):
    """Тесты модели сети"""
    
    def test_network_initialization(self):
        """Тест инициализации сети"""
        network = NetworkTopology()
        
        network.add_node("node1", "T-GM", (0, 0))
        network.add_node("node2", "gNB", (100, 0))
        
        self.assertIn("node1", network.nodes)
        self.assertIn("node2", network.nodes)
        
    def test_link_transmission(self):
        """Тест передачи по линку"""
        network = NetworkTopology()
        
        network.add_node("node1", "T-GM")
        network.add_node("node2", "gNB")
        
        network.add_link("link1", "node1", "node2", latency_mean=0.001)
        
        delay, path = network.transmit_packet("node1", "node2", 1000, TrafficClass.SYNC)
        
        self.assertGreater(delay, 0)
        self.assertEqual(path, ["node1", "node2"])

if __name__ == '__main__':
    unittest.main()
