#!/usr/bin/env python3
"""
Мониторинг прогресса симуляции
"""
import time
import os
import sys
from datetime import datetime

def monitor_simulation(log_file='simulation.log'):
    """Мониторинг лога симуляции в реальном времени"""
    print("\n" + "="*60)
    print("МОНИТОРИНГ СИМУЛЯЦИИ 5G")
    print("="*60)
    print("Нажмите Ctrl+C для остановки мониторинга\n")
    
    try:
        with open(log_file, 'r') as f:
            # Переходим в конец файла
            f.seek(0, 2)
            
            while True:
                line = f.readline()
                if line:
                    if 'Прогресс:' in line:
                        # Выделяем прогресс цветом
                        print(f"\033[92m{line.strip()}\033[0m")
                    elif 'TAE:' in line:
                        print(f"\033[94m{line.strip()}\033[0m")
                    elif 'ERROR' in line or 'Ошибка' in line:
                        print(f"\033[91m{line.strip()}\033[0m")
                    elif 'WARNING' in line:
                        print(f"\033[93m{line.strip()}\033[0m")
                    else:
                        print(line.strip())
                else:
                    time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n\nМониторинг остановлен")
    except FileNotFoundError:
        print(f"Файл {log_file} не найден. Запустите симуляцию сначала.")

if __name__ == "__main__":
    monitor_simulation()
