"""
Моделирование высокоточных осцилляторов согласно ITU-T G.8261, G.8273
"""
import numpy as np
from typing import Dict, List, Tuple, Optional, Deque
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import deque
import math

logger = logging.getLogger(__name__)

class OscillatorType(Enum):
    """Типы осцилляторов согласно ITU-T G.8261"""
    OCXO = "OCXO"       # Oven Controlled Crystal Oscillator
    TCXO = "TCXO"       # Temperature Compensated XO
    Rb = "Rb"          # Rubidium
    Cs = "Cs"          # Cesium
    MEMS = "MEMS"      # MEMS Oscillator
    GNSS_DISC = "GNSS_DISC"  # GNSS Disciplined

@dataclass
class OscillatorParameters:
    """Параметры осциллятора"""
    type: OscillatorType = OscillatorType.OCXO
    nominal_freq: float = 10e6  # 10 MHz
    aging_rate: float = 1e-10   # Старение, 1e-10/день
    temperature_coeff: float = 1e-8  # Температурный коэффициент
    phase_noise_dbc: Dict[float, float] = field(default_factory=lambda: {
        1: -80,    # 1 Hz offset: -80 dBc/Hz
        10: -110,  # 10 Hz offset
        100: -130, # 100 Hz offset
        1e3: -145, # 1 kHz offset
        10e3: -150 # 10 kHz offset
    })
    holdover_stability: float = 1e-9  # Стабильность в режиме холдовера
    class_type: str = "Class B"  # Класс часов G.8273

class HighPrecisionClock:
    """Модель высокоточных часов для сетей 5G"""
    
    def __init__(self, 
                 clock_id: str,
                 osc_params: OscillatorParameters,
                 clock_class: str = "Class B"):
        """
        Args:
            clock_id: Идентификатор часов
            osc_params: Параметры осциллятора
            clock_class: Класс часов согласно G.8273 (A, B, C, D)
        """
        self.clock_id = clock_id
        self.osc_params = osc_params
        self.clock_class = clock_class
        
        # Состояние часов
        self.time_error = 1e-12  # Начальная ошибка времени (не ноль!)
        self.frequency_error = 1e-12  # Начальная ошибка частоты
        self.phase_error = 1e-12  # Начальная фазовая ошибка
        
        # Исторические данные
        self.time_history = []  # Ошибки времени
        self.freq_history = []  # Ошибки частоты
        self.phase_history = []  # Фазовые ошибки
        self.timestamps = []  # Метки времени
        
        # Параметры шумов
        self._setup_noise_models()
        
        # Статус
        self.in_holdover = False
        self.lock_time = 0
        self.last_update_time = 0
        
        # PI контроллер для дисциплинирования
        self.kp = 0.01  # Пропорциональный коэффициент
        self.ki = 0.001  # Интегральный коэффициент
        self.integral_error = 0.0
        
        # Случайное блуждание
        self._rw_frequency = 0.0
        
        logger.info(f"Инициализированы часы {clock_id}, класс {clock_class}, тип {osc_params.type}")
    
    def _setup_noise_models(self):
        """Настройка моделей шумов для осциллятора"""
        # Шумы для разных типов осцилляторов
        osc_type = self.osc_params.type
        
        if osc_type == OscillatorType.Cs:
            # Самые точные часы
            self.noise_level = 1e-12
        elif osc_type == OscillatorType.Rb:
            self.noise_level = 1e-11
        elif osc_type == OscillatorType.OCXO:
            self.noise_level = 5e-11
        elif osc_type == OscillatorType.TCXO:
            self.noise_level = 1e-10
        else:  # MEMS
            self.noise_level = 1e-9
        
        # Моделирование температурных эффектов
        self.temperature_history = deque(maxlen=1000)
        self.temp_noise_amplitude = 0.001  # K
        
        # Счетчик для накопления ошибки
        self.drift_accumulator = 0.0
    
    def update(self, 
               current_time: float, 
               reference_error: Optional[float] = None,
               control_input: float = 0.0,
               temperature: float = 25.0):
        """
        Обновление состояния часов
        
        Args:
            current_time: Текущее абсолютное время (сек)
            reference_error: Ошибка относительно референса (если есть)
            control_input: Управляющее воздействие от PLL
            temperature: Температура окружения
        """
        dt = current_time - self.last_update_time if self.last_update_time > 0 else 0.01
        
        # Ограничиваем dt разумными пределами
        dt = min(dt, 1.0)
        
        # Основные источники ошибок:
        
        # 1. Тепловой шум (белый шум)
        thermal_noise = np.random.normal(0, self.noise_level) * np.sqrt(dt)
        
        # 2. Фликкер-шум (1/f шум)
        flicker_noise = np.random.normal(0, self.noise_level * 0.1) * dt
        
        # 3. Случайное блуждание частоты (дрейф)
        self._rw_frequency += np.random.normal(0, self.noise_level * 0.01) * dt
        random_walk = self._rw_frequency
        
        # 4. Эффект старения
        aging = self.osc_params.aging_rate * dt / 86400  # В день
        
        # 5. Температурный эффект
        self.temperature_history.append(temperature)
        if len(self.temperature_history) > 10:
            temp_change = temperature - np.mean(list(self.temperature_history)[-10:])
        else:
            temp_change = 0
        temp_effect = self.osc_params.temperature_coeff * temp_change * dt
        
        # Суммарная ошибка частоты
        frequency_noise = thermal_noise + flicker_noise + random_walk + aging + temp_effect
        
        # Если есть референс и не в холдовере - корректируем
        if reference_error is not None and not self.in_holdover and abs(reference_error) < 1e-6:
            # PI контроллер
            proportional = self.kp * reference_error
            self.integral_error += self.ki * reference_error * dt
            self.integral_error = np.clip(self.integral_error, -1e-8, 1e-8)
            correction = proportional + self.integral_error
            
            # Применяем коррекцию
            frequency_noise -= correction
        
        # Обновляем частоту
        self.frequency_error += frequency_noise
        self.frequency_error = np.clip(self.frequency_error, -1e-8, 1e-8)  # Ограничиваем
        
        # Обновляем ошибку времени (интегрируем частоту)
        self.time_error += self.frequency_error * dt
        
        # Добавляем небольшой шум времени
        self.time_error += np.random.normal(0, self.noise_level * 0.1) * dt
        
        # Ограничиваем ошибку времени разумными пределами (до 100 мкс)
        self.time_error = np.clip(self.time_error, -1e-4, 1e-4)
        
        # Сохраняем историю (ограничиваем размер)
        if len(self.time_history) > 10000:
            self.time_history = self.time_history[-5000:]
            self.freq_history = self.freq_history[-5000:]
            self.phase_history = self.phase_history[-5000:]
            self.timestamps = self.timestamps[-5000:]
        
        self.time_history.append(self.time_error)
        self.freq_history.append(self.frequency_error)
        self.timestamps.append(current_time)
        
        self.last_update_time = current_time
        
        return self.time_error
    
    def enter_holdover(self):
        """Переход в режим холдовера"""
        self.in_holdover = True
        logger.warning(f"Часы {self.clock_id} перешли в режим холдовера")
    
    def exit_holdover(self):
        """Выход из режима холдовера"""
        self.in_holdover = False
        self.integral_error = 0  # Сброс интегральной составляющей
    
    def get_mtie(self, tau: float = 1.0) -> float:
        """Расчет MTIE для заданного интервала tau"""
        if len(self.time_history) < 100:
            return abs(self.time_error)
        
        # Определяем интервал между измерениями
        if len(self.timestamps) > 1:
            time_interval = self.timestamps[1] - self.timestamps[0]
        else:
            time_interval = 0.01
        
        if time_interval <= 0:
            return abs(self.time_error)
            
        n = int(tau / time_interval)
        if n >= len(self.time_history):
            n = len(self.time_history) // 2
        
        if n < 2:
            return abs(self.time_error)
        
        mtie_values = []
        for i in range(len(self.time_history) - n):
            window = self.time_history[i:i+n]
            if len(window) > 1:
                mtie_values.append(np.max(window) - np.min(window))
        
        return np.max(mtie_values) if mtie_values else abs(self.time_error)
    
    def get_tdev(self, tau: float = 1.0) -> float:
        """Расчет TDEV для заданного интервала tau"""
        if len(self.time_history) < 100:
            return abs(self.time_error)
        
        # Определяем интервал между измерениями
        if len(self.timestamps) > 1:
            time_interval = self.timestamps[1] - self.timestamps[0]
        else:
            time_interval = 0.01
        
        if time_interval <= 0:
            return abs(self.time_error)
            
        n = int(tau / time_interval)
        if n < 2:
            return abs(self.time_error)
        
        # Берем последние 1000 точек для расчета
        phase_samples = np.array(self.time_history[-1000:])
        N = len(phase_samples)
        
        if N < 10:
            return abs(self.time_error)
        
        # Ограничиваем m
        max_m = min(n, N // 4)
        if max_m < 2:
            return abs(self.time_error)
        
        tdev_values = []
        for m in range(1, max_m + 1):
            sum_val = 0
            count = 0
            for i in range(N - 3*m):
                try:
                    diff = (phase_samples[i + 3*m] - 3*phase_samples[i + 2*m] + 
                            3*phase_samples[i + m] - phase_samples[i])
                    sum_val += diff ** 2
                    count += 1
                except IndexError:
                    continue
            
            if count > 0:
                tdev = np.sqrt(sum_val / (6 * count)) * m * time_interval
                tdev_values.append(tdev)
        
        return tdev_values[-1] if tdev_values else abs(self.time_error)
    
    def get_tae(self) -> float:
        """Возвращает текущую TAE (Time Alignment Error)"""
        return abs(self.time_error)
