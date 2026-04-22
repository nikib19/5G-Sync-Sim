"""
Сбор и анализ метрик синхронизации
"""
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
import logging
from collections import defaultdict, deque
import time

logger = logging.getLogger(__name__)

@dataclass
class MetricRecord:
    """Запись метрики"""
    timestamp: float
    clock_id: str
    metric_type: str
    value: float
    metadata: Dict[str, Any] = field(default_factory=dict)

class MetricsCollector:
    """Сборщик метрик"""
    
    def __init__(self):
        self.metrics = defaultdict(list)
        self.start_time = time.time()
        
    def collect(self, 
                timestamp: float,
                clocks: Dict,
                ptp_clocks: Dict,
                network: Any):
        """Сбор метрик"""
        
        # Метрики часов
        for clock_id, clock in clocks.items():
            # TAE (Time Alignment Error)
            tae = clock.get_tae()
            self._add_metric(timestamp, clock_id, 'tae', tae)
            
            # Частота
            self._add_metric(timestamp, clock_id, 'frequency_error', clock.frequency_error)
            
            # MTIE и TDEV для разных tau
            for tau in [0.1, 0.5, 1.0, 5.0]:
                mtie = clock.get_mtie(tau)
                tdev = clock.get_tdev(tau)
                self._add_metric(timestamp, clock_id, f'mtie_{tau}s', mtie)
                self._add_metric(timestamp, clock_id, f'tdev_{tau}s', tdev)
        
        # Метрики PTP
        for clock_id, ptp_clock in ptp_clocks.items():
            offset = ptp_clock.get_offset()
            path_delay = ptp_clock.get_path_delay()
            
            self._add_metric(timestamp, clock_id, 'ptp_offset', offset)
            self._add_metric(timestamp, clock_id, 'ptp_path_delay', path_delay)
        
        # Сетевые метрики
        if network:
            pdv_stats = network.calculate_pdv_statistics()
            for link_id, stats in pdv_stats.items():
                for stat_name, stat_value in stats.items():
                    if isinstance(stat_value, (int, float)):
                        self._add_metric(timestamp, link_id, f'pdv_{stat_name}', stat_value)
    
    def _add_metric(self, timestamp: float, entity_id: str, 
                   metric_type: str, value: float, metadata: Optional[Dict] = None):
        """Добавление метрики"""
        record = MetricRecord(
            timestamp=timestamp,
            clock_id=entity_id,
            metric_type=metric_type,
            value=value,
            metadata=metadata or {}
        )
        
        key = f"{entity_id}_{metric_type}"
        self.metrics[key].append(record)
    
    def get_metrics_summary(self) -> Dict:
        """Получение сводки метрик"""
        summary = {}
        
        for key, records in self.metrics.items():
            if not records:
                continue
                
            values = [r.value for r in records]
            entity_id, metric_type = key.split('_', 1)
            
            if entity_id not in summary:
                summary[entity_id] = {}
            
            summary[entity_id][metric_type] = {
                'count': len(values),
                'mean': float(np.mean(values)),
                'std': float(np.std(values)),
                'min': float(np.min(values)),
                'max': float(np.max(values)),
                'percentile_95': float(np.percentile(values, 95)),
                'percentile_99': float(np.percentile(values, 99))
            }
        
        return summary
    
    def get_tae_compliance(self, max_tae: float = 1.5e-6) -> Dict:
        """Проверка соответствия TAE требованиям 3GPP"""
        compliance = {}
        
        for key, records in self.metrics.items():
            if not key.endswith('_tae'):
                continue
            
            entity_id = key.replace('_tae', '')
            tae_values = [r.value for r in records]
            
            max_tae_value = np.max(tae_values)
            mean_tae_value = np.mean(tae_values)
            
            compliant = max_tae_value <= max_tae
            
            compliance[entity_id] = {
                'compliant': bool(compliant),
                'max_tae': float(max_tae_value),
                'mean_tae': float(mean_tae_value),
                'requirement': float(max_tae),
                'margin': float(max_tae - max_tae_value if compliant else max_tae_value - max_tae)
            }
            
            if not compliant:
                compliance[entity_id]['reason'] = \
                    f"TAE превышает требование: {max_tae_value*1e6:.2f} мкс > {max_tae*1e6:.2f} мкс"
        
        return compliance
    
    def export_to_csv(self, filename: str):
        """Экспорт метрик в CSV"""
        import pandas as pd
        
        data = []
        for key, records in self.metrics.items():
            entity_id, metric_type = key.split('_', 1)
            for record in records:
                data.append({
                    'timestamp': record.timestamp,
                    'entity_id': entity_id,
                    'metric_type': metric_type,
                    'value': record.value,
                    **record.metadata
                })
        
        if data:
            df = pd.DataFrame(data)
            df.to_csv(filename, index=False)
            logger.info(f"Метрики экспортированы в {filename}")
        else:
            logger.warning("Нет данных для экспорта")
