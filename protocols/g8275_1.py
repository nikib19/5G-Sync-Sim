"""
Профиль G.8275.1 (Full Timing Support) для сетей 5G
Согласно ITU-T G.8275.1
"""
import numpy as np
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class G8275_1Profile:
    """Реализация профиля G.8275.1 - Full Timing Support"""
    
    def __init__(self):
        self.name = "G.8275.1"
        self.description = "Full Timing Support Profile for 5G networks"
        
        # Параметры профиля
        self.sync_interval = 0.125  # 8 раз в секунду
        self.announce_interval = 2.0  # 2 секунды
        self.delay_req_interval = 1.0  # 1 секунда
        
        # Требования к точности
        self.max_tae = 1.5e-6  # 1.5 мкс согласно 3GPP
        self.max_frequency_error = 16e-9  # 16 ppb
        
        # Классы часов
        self.clock_classes = {
            'PRTC': {'accuracy': 100e-9, 'noise': 1e-11},
            'T-GM': {'accuracy': 150e-9, 'noise': 5e-11},
            'T-BC': {'accuracy': 200e-9, 'noise': 1e-10},
            'T-TSC': {'accuracy': 1.5e-6, 'noise': 5e-10}
        }
    
    def validate_configuration(self, config: Dict) -> bool:
        """Проверка конфигурации на соответствие профилю"""
        required_params = ['ptp_enabled', 'synce_enabled', 'unicast_mode']
        
        for param in required_params:
            if param not in config:
                logger.error(f"Отсутствует обязательный параметр: {param}")
                return False
        
        if not config['ptp_enabled']:
            logger.error("PTP должен быть включен для G.8275.1")
            return False
        
        if not config['synce_enabled']:
            logger.warning("SyncE рекомендуется для G.8275.1")
        
        return True
    
    def calculate_max_hops(self, target_accuracy: float) -> int:
        """Расчет максимального количества хопов для заданной точности"""
        # Формула расчета накопления ошибки
        per_hop_error = 100e-9  # 100 нс на хоп
        
        max_hops = int(target_accuracy / per_hop_error)
        return max(1, min(max_hops, 10))  # Ограничение 10 хопами
    
    def get_timing_requirements(self, node_type: str) -> Dict:
        """Получение требований к синхронизации для типа узла"""
        if node_type in self.clock_classes:
            return self.clock_classes[node_type]
        
        # Значения по умолчанию
        return {'accuracy': 1.5e-6, 'noise': 1e-9}
    
    def check_compliance(self, tae_values: List[float]) -> Dict:
        """Проверка соответствия требованиям 3GPP"""
        if not tae_values:
            return {'compliant': False, 'reason': 'Нет данных'}
        
        max_tae = np.max(np.abs(tae_values))
        mean_tae = np.mean(np.abs(tae_values))
        std_tae = np.std(tae_values)
        
        compliant = max_tae <= self.max_tae
        
        result = {
            'compliant': compliant,
            'max_tae': max_tae,
            'mean_tae': mean_tae,
            'std_tae': std_tae,
            'requirement': self.max_tae,
            'margin': self.max_tae - max_tae if compliant else max_tae - self.max_tae
        }
        
        if not compliant:
            result['reason'] = f"Превышена максимальная TAE: {max_tae*1e6:.2f} мкс > {self.max_tae*1e6:.2f} мкс"
        
        return result
