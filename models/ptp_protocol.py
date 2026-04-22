"""
Реализация IEEE 1588v2 PTP протокола
"""
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import logging
import time
from collections import deque, defaultdict

logger = logging.getLogger(__name__)

class PTPMessageType(Enum):
    """Типы PTP сообщений"""
    SYNC = 0x0
    DELAY_REQ = 0x1
    FOLLOW_UP = 0x8
    DELAY_RESP = 0x9
    ANNOUNCE = 0xB

class ClockState(Enum):
    """Состояния часов PTP"""
    INITIALIZING = "INITIALIZING"
    FREQUENCY_LOCKED = "FREQUENCY_LOCKED"
    PHASE_ALIGNED = "PHASE_ALIGNED"
    HOLDOVER = "HOLDOVER"
    FAULTY = "FAULTY"

@dataclass
class PTPMessage:
    """PTP сообщение"""
    message_type: PTPMessageType
    source_port_id: str
    sequence_id: int
    timestamp: float
    correction_field: float = 0.0
    payload: Optional[bytes] = None

class PTPPort:
    """PTP порт"""
    
    def __init__(self, port_id: str, role: str = "slave"):
        self.port_id = port_id
        self.role = role
        self.state = ClockState.INITIALIZING
        self.mean_path_delay = 0.0
        
        # Измерения
        self.sync_timestamps = {}  # sequence_id -> timestamp
        self.delay_req_timestamps = {}  # sequence_id -> timestamp
        
        # Статистика
        self.sync_count = 0
        self.delay_req_count = 0
        
    def record_sync_arrival(self, seq_id: int, timestamp: float):
        """Запись времени прибытия Sync сообщения"""
        self.sync_timestamps[seq_id] = timestamp
        self.sync_count += 1
    
    def record_delay_req_departure(self, seq_id: int, timestamp: float):
        """Запись времени отправки Delay_Req"""
        self.delay_req_timestamps[seq_id] = timestamp
        self.delay_req_count += 1
    
    def get_sync_timestamp(self, seq_id: int) -> Optional[float]:
        """Получение времени прибытия Sync"""
        return self.sync_timestamps.get(seq_id)

class MovingAverageFilter:
    """Фильтр скользящего среднего"""
    
    def __init__(self, window_size: int = 32):
        self.window_size = window_size
        self.buffer = deque(maxlen=window_size)
        self.last_value = 0.0
        
    def filter(self, value: float) -> float:
        """Фильтрация значения"""
        self.buffer.append(value)
        if len(self.buffer) < 3:
            self.last_value = value
            return value
        
        # Отбрасываем выбросы
        values = list(self.buffer)
        median = np.median(values)
        std = np.std(values)
        
        # Отбрасываем значения больше 3 сигм
        filtered = [v for v in values if abs(v - median) < 3 * std]
        
        if filtered:
            self.last_value = np.mean(filtered)
        else:
            self.last_value = median
        
        return self.last_value

class PIPServo:
    """PI сервопривод для управления часами"""
    
    def __init__(self, kp: float = 0.1, ki: float = 0.01):
        self.kp = kp
        self.ki = ki
        self.integral = 0.0
        self.last_update = time.time()
        
        # Ограничения
        self.max_frequency_adjustment = 1e-7  # 0.1 ppm
        self.max_integral = 1e-8
        
    def update(self, offset: float) -> float:
        """Обновление сервопривода"""
        current_time = time.time()
        dt = current_time - self.last_update
        
        if dt <= 0:
            return 0.0
        
        # Ограничиваем входной offset
        offset = np.clip(offset, -1e-6, 1e-6)  # ±1 мкс
        
        # Пропорциональная составляющая
        proportional = self.kp * offset
        
        # Интегральная составляющая
        self.integral += self.ki * offset * dt
        
        # Ограничение интегральной составляющей
        self.integral = np.clip(self.integral, -self.max_integral, self.max_integral)
        
        # Общая коррекция
        correction = proportional + self.integral
        
        # Ограничение коррекции
        correction = np.clip(correction,
                           -self.max_frequency_adjustment,
                           self.max_frequency_adjustment)
        
        self.last_update = current_time
        
        return correction

class PTPClock:
    """Реализация PTP часов"""
    
    def __init__(self, 
                 clock_id: str,
                 clock_class: int = 248,  # Default Class
                 profile: str = "G.8275.1"):
        self.clock_id = clock_id
        self.clock_class = clock_class
        self.profile = profile
        self.state = ClockState.INITIALIZING
        
        # Порты
        self.ports: Dict[str, PTPPort] = {}
        
        # Данные синхронизации
        self.offset_from_master = 0.0
        self.mean_path_delay = 0.0
        self.peer_delay = 0.0
        
        # Фильтры
        self.offset_filter = MovingAverageFilter(window_size=64)
        self.delay_filter = MovingAverageFilter(window_size=32)
        
        # Сервопривод
        self.servo = PIPServo()
        
        # Статистика
        self.sequence_counter = 0
        self.offset_history = deque(maxlen=1000)
        self.delay_history = deque(maxlen=1000)
        
        # Временные метки для расчетов
        self.last_sync_t1 = 0
        self.last_sync_t2 = 0
        self.last_sync_seq = -1
        
        logger.info(f"Инициализирован PTP Clock {clock_id}, профиль {profile}")
    
    def add_port(self, port_id: str, role: str = "slave"):
        """Добавление порта"""
        port = PTPPort(port_id, role)
        self.ports[port_id] = port
    
    def process_sync(self, port_id: str, sync_msg: PTPMessage, arrival_time: float) -> Optional[PTPMessage]:
        """Обработка Sync сообщения"""
        if port_id not in self.ports:
            return None
        
        port = self.ports[port_id]
        
        # Запись времени прибытия
        port.record_sync_arrival(sync_msg.sequence_id, arrival_time)
        
        # Сохраняем для расчета
        self.last_sync_t2 = arrival_time
        self.last_sync_seq = sync_msg.sequence_id
        
        # Если мы slave, отправляем Delay_Req
        if port.role == "slave":
            self.sequence_counter += 1
            delay_req = PTPMessage(
                message_type=PTPMessageType.DELAY_REQ,
                source_port_id=port_id,
                sequence_id=self.sequence_counter,
                timestamp=time.time()
            )
            port.record_delay_req_departure(self.sequence_counter, time.time())
            return delay_req
        
        return None
    
    def process_follow_up(self, port_id: str, follow_up_msg: PTPMessage):
        """Обработка Follow_Up сообщения"""
        if port_id not in self.ports:
            return
        
        port = self.ports[port_id]
        
        # Получение времени отправки Sync
        t1 = follow_up_msg.correction_field
        self.last_sync_t1 = t1
        
        # Получение времени прибытия Sync
        t2 = port.get_sync_timestamp(follow_up_msg.sequence_id)
        
        if t2 is not None and t1 > 0:
            # Предварительный расчет offset
            raw_offset = t2 - t1 - port.mean_path_delay
            
            # Фильтрация
            filtered_offset = self.offset_filter.filter(raw_offset)
            self.offset_from_master = filtered_offset
            
            # Коррекция часов через сервопривод
            correction = self.servo.update(filtered_offset)
            
            # Сохранение в историю
            self.offset_history.append({
                'timestamp': time.time(),
                'raw_offset': raw_offset,
                'filtered_offset': filtered_offset,
                'correction': correction
            })
    
    def process_delay_resp(self, port_id: str, delay_resp_msg: PTPMessage):
        """Обработка Delay_Resp сообщения"""
        if port_id not in self.ports:
            return
        
        port = self.ports[port_id]
        
        # t3 - время получения Delay_Req мастером (в correction_field)
        t3 = delay_resp_msg.correction_field
        
        # t4 - время отправки Delay_Resp (timestamp)
        t4 = delay_resp_msg.timestamp
        
        # Получение t1 и t2 для этого sequence_id
        t2 = port.get_sync_timestamp(delay_resp_msg.sequence_id)
        
        if t2 is not None and t3 > 0 and self.last_sync_t1 > 0:
            # Расчет задержки пути
            raw_delay = ((t2 - self.last_sync_t1) + (t4 - t3)) / 2
            
            # Фильтрация
            if raw_delay > 0 and raw_delay < 0.01:  # Отбрасываем нереалистичные значения
                filtered_delay = self.delay_filter.filter(raw_delay)
                port.mean_path_delay = filtered_delay
                self.mean_path_delay = filtered_delay
                
                # Сохранение в историю
                self.delay_history.append({
                    'timestamp': time.time(),
                    'raw_delay': raw_delay,
                    'filtered_delay': filtered_delay
                })
    
    def generate_sync(self, port_id: str) -> PTPMessage:
        """Генерация Sync сообщения"""
        if port_id not in self.ports:
            return None
        
        self.sequence_counter += 1
        sync_msg = PTPMessage(
            message_type=PTPMessageType.SYNC,
            source_port_id=port_id,
            sequence_id=self.sequence_counter,
            timestamp=time.time()
        )
        
        return sync_msg
    
    def generate_follow_up(self, port_id: str, sync_msg: PTPMessage) -> PTPMessage:
        """Генерация Follow_Up сообщения"""
        follow_up = PTPMessage(
            message_type=PTPMessageType.FOLLOW_UP,
            source_port_id=port_id,
            sequence_id=sync_msg.sequence_id,
            timestamp=time.time(),
            correction_field=sync_msg.timestamp  # Точное время отправки Sync
        )
        
        return follow_up
    
    def get_offset(self) -> float:
        """Получение текущего offset"""
        return self.offset_from_master
    
    def get_path_delay(self) -> float:
        """Получение задержки пути"""
        return self.mean_path_delay
