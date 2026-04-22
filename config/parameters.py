"""
Параметры конфигурации симуляции
"""
from typing import Dict, Any

# Параметры по умолчанию
DEFAULT_CONFIG = {
    'simulation': {
        'duration': 600,  # Длительность симуляции (сек)
        'time_step': 0.01,  # Шаг симуляции (сек)
        'scenario': 'normal_operation',
        'random_seed': 42
    },
    'network': {
        'traffic_intensity': 0.5,  # Интенсивность фонового трафика (0-1)
        'background_traffic': True,
        'pdv_model': 'M/M/1',
        'default_latency': 0.001,  # 1 мс
        'default_asymmetry': 10e-9  # 10 нс
    },
    'clocks': {
        'default_class': 'Class C',
        'temperature_variation': True,
        'holdover_enabled': True
    },
    'protocols': {
        'ptp_profile': 'G.8275.1',
        'ptp_enabled': True,
        'synce_enabled': False,
        'sync_interval': 0.125  # 8 Гц
    },
    'output': {
        'save_metrics': True,
        'generate_plots': True,
        'generate_report': True,
        'output_dir': 'results',
        'log_level': 'INFO'
    }
}

# Требования 3GPP
TGPP_REQUIREMENTS = {
    'time_alignment_error': {
        'intra_band_contiguous_ca': 260e-9,  # 260 нс
        'intra_band_non_contiguous_ca': 3e-6,  # 3 мкс
        'inter_band_ca': 3e-6,  # 3 мкс
        'tdd': 1.5e-6,  # 1.5 мкс
        'co_mp': 1.5e-6,  # 1.5 мкс
        'default': 1.5e-6  # 1.5 мкс
    },
    'frequency_error': {
        'normal': 0.1e-6,  # 0.1 ppm
        'enhanced': 0.05e-6,  # 0.05 ppm
        'default': 0.1e-6
    }
}

# Классы часов G.8273
CLOCK_CLASSES = {
    'Class A': {
        'time_error': 100e-9,  # 100 нс
        'frequency_error': 0.01e-6,  # 0.01 ppm
        'holdover_stability': 1e-9  # 1e-9/день
    },
    'Class B': {
        'time_error': 150e-9,  # 150 нс
        'frequency_error': 0.05e-6,  # 0.05 ppm
        'holdover_stability': 5e-9  # 5e-9/день
    },
    'Class C': {
        'time_error': 200e-9,  # 200 нс
        'frequency_error': 0.1e-6,  # 0.1 ppm
        'holdover_stability': 10e-9  # 10e-9/день
    },
    'Class D': {
        'time_error': 1.5e-6,  # 1.5 мкс
        'frequency_error': 0.5e-6,  # 0.5 ppm
        'holdover_stability': 50e-9  # 50e-9/день
    }
}

# Параметры осцилляторов
OSCILLATOR_PARAMS = {
    'Cs': {
        'aging_rate': 1e-13,
        'temperature_coeff': 1e-11,
        'phase_noise': -140,
        'cost': 'very_high'
    },
    'Rb': {
        'aging_rate': 1e-11,
        'temperature_coeff': 1e-9,
        'phase_noise': -130,
        'cost': 'high'
    },
    'OCXO': {
        'aging_rate': 1e-10,
        'temperature_coeff': 1e-8,
        'phase_noise': -120,
        'cost': 'medium'
    },
    'TCXO': {
        'aging_rate': 1e-9,
        'temperature_coeff': 1e-7,
        'phase_noise': -110,
        'cost': 'low'
    },
    'MEMS': {
        'aging_rate': 1e-8,
        'temperature_coeff': 1e-6,
        'phase_noise': -90,
        'cost': 'very_low'
    }
}
