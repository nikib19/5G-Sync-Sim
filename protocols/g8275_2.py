"""
Профиль G.8275.2 (Partial Timing Support) для сетей 5G
Согласно ITU-T G.8275.2
"""
import numpy as np
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class G8275_2Profile:
    """Реализация профиля G.8275.2 - Partial Timing Support"""
    
    def __init__(self):
        self.name = "G.8275.2"
        self.description = "Partial Timing Support Profile for 5G networks"
        
        # Параметры профиля
        self.sync_interval = 1.0  # 1 раз в секунду
        self.announce_interval = 4.0  # 4 секунды
        self.delay_req_interval = 2.0  # 2 секунды
        
        # Требования к точности (менее строгие чем G.8275.1)
        self.max_tae = 10e-6  # 10 мкс
        self.max_frequency_error = 50e-9  # 50 ppb
        
        # Классы часов
        self.clock_classes = {
            'T-GM': {'accuracy': 500e-9, 'noise': 1e-10},
            'T-BC': {'accuracy': 1e-6, 'noise': 5e-10},
            'T-TSC': {'accuracy': 10e-6, 'noise': 1e-9}
        }
    
    def validate_configuration(self, config: Dict) -> bool:
        """Проверка конфигурации на соответствие профилю"""
        required_params = ['ptp_enabled', 'assisted_partial_timing']
        
        for param in required_params:
            if param not in config:
                logger.error(f"Отсутствует обязательный параметр: {param}")
                return False
        
        if not config['ptp_enabled']:
            logger.error("PTP должен быть включен для G.8275.2")
            return False
        
        return True
    
    def calculate_max_hops(self, target_accuracy: float) -> int:
        """Расчет максимального количества хопов для заданной точности"""
        # Более либеральные требования
        per_hop_error = 500e-9  # 500 нс на хоп
        
        max_hops = int(target_accuracy / per_hop_error)
        return max(1, min(max_hops, 15))  # Ограничение 15 хопами
    
    def get_timing_requirements(self, node_type: str) -> Dict:
        """Получение требований к синхронизации для типа узла"""
        if node_type in self.clock_classes:
            return self.clock_classes[node_type]
        
        # Значения по умолчанию
        return {'accuracy': 10e-6, 'noise': 1e-9}
    
    def check_compliance(self, tae_values: List[float]) -> Dict:
        """Проверка соответствия требованиям"""
        if not tae_values:
            return {'compliant': False, 'reason': 'Нет данных'}
        
        max_tae = np.max(np.abs(tae_values))
        mean_tae = np.mean(np.abs(tae_values))
        
        compliant = max_tae <= self.max_tae
        
        result = {
            'compliant': compliant,
            'max_tae': max_tae,
            'mean_tae': mean_tae,
            'requirement': self.max_tae,
            'margin': self.max_tae - max_tae if compliant else max_tae - self.max_tae
        }
        
        if not compliant:
            result['reason'] = f"Превышена максимальная TAE: {max_tae*1e6:.2f} мкс > {self.max_tae*1e6:.2f} мкс"
        
        return result
