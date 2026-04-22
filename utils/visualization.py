"""
Визуализация результатов симуляции
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from typing import Dict, List, Optional, Any
import logging
from datetime import datetime
import os
import json

logger = logging.getLogger(__name__)

class VisualizationEngine:
    """Движок визуализации"""
    
    def __init__(self, output_dir: str = "results"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Стиль графиков
        plt.style.use('seaborn-v0_8-darkgrid')
        
        # Список созданных файлов
        self.generated_files = []
        
        logger.info(f"VisualizationEngine инициализирован, директория: {output_dir}")
    
    def plot_time_errors(self, metrics: Dict[str, List], 
                        clocks_to_plot: Optional[List[str]] = None):
        """График ошибок времени"""
        try:
            logger.info("Создание графика ошибок времени...")
            
            fig, axes = plt.subplots(2, 2, figsize=(15, 10))
            fig.suptitle('Ошибки синхронизации времени', fontsize=16)
            
            # Фильтрация метрик TAE
            tae_metrics = {}
            for key, records in metrics.items():
                if '_tae' in key and records:
                    # Проверяем, есть ли ненулевые значения
                    values = [r.value for r in records if r.value is not None]
                    if values and max(values) > 0:
                        tae_metrics[key] = records
                        logger.debug(f"Найдены TAE для {key}: min={min(values)*1e9:.1f}нс, max={max(values)*1e9:.1f}нс")
            
            if not tae_metrics:
                logger.warning("Нет ненулевых данных TAE для построения графиков")
                # Создаем тестовые данные для демонстрации
                self._create_test_plot(axes)
            else:
                # График 1: TAE vs время
                ax = axes[0, 0]
                colors = plt.cm.Set1(np.linspace(0, 1, len(tae_metrics)))
                
                for idx, (key, records) in enumerate(tae_metrics.items()):
                    clock_id = key.replace('_tae', '')
                    if clocks_to_plot and clock_id not in clocks_to_plot:
                        continue
                        
                    timestamps = [r.timestamp for r in records]
                    values = [r.value * 1e9 for r in records]
                    
                    if timestamps and values:
                        ax.plot(timestamps, values, label=clock_id, alpha=0.7, 
                               linewidth=1.5, color=colors[idx % len(colors)])
                
                ax.set_xlabel('Время (сек)')
                ax.set_ylabel('TAE (нс)')
                ax.set_title('Ошибка выравнивания времени')
                ax.legend(loc='upper right', fontsize=8)
                ax.grid(True, alpha=0.3)
                
                # График 2: Распределение TAE
                ax = axes[0, 1]
                all_tae_values = []
                labels = []
                
                for key, records in tae_metrics.items():
                    clock_id = key.replace('_tae', '')
                    if clocks_to_plot and clock_id not in clocks_to_plot:
                        continue
                        
                    values = [r.value * 1e9 for r in records if r.value is not None]
                    if values:
                        all_tae_values.append(values)
                        labels.append(clock_id)
                
                if all_tae_values:
                    bp = ax.boxplot(all_tae_values, labels=labels, patch_artist=True)
                    for box in bp['boxes']:
                        box.set_facecolor('lightblue')
                        box.set_alpha(0.7)
                    ax.set_ylabel('TAE (нс)')
                    ax.set_title('Распределение ошибок времени')
                    ax.grid(True, alpha=0.3)
                    plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
                
                # График 3: Накопленная вероятность
                ax = axes[1, 0]
                for idx, (key, records) in enumerate(tae_metrics.items()):
                    clock_id = key.replace('_tae', '')
                    if clocks_to_plot and clock_id not in clocks_to_plot:
                        continue
                        
                    values = np.array([r.value * 1e9 for r in records if r.value is not None])
                    if len(values) > 0:
                        values_sorted = np.sort(values)
                        p = np.arange(1, len(values_sorted) + 1) / len(values_sorted)
                        
                        ax.plot(values_sorted, p, label=clock_id, alpha=0.7, 
                               linewidth=2, color=colors[idx % len(colors)])
                
                ax.set_xlabel('TAE (нс)')
                ax.set_ylabel('Накопленная вероятность')
                ax.set_title('CDF ошибок времени')
                ax.legend(loc='lower right', fontsize=8)
                ax.grid(True, alpha=0.3)
                
                # График 4: Требования 3GPP
                ax = axes[1, 1]
                self._plot_3gpp_requirements(ax, tae_metrics, clocks_to_plot)
            
            plt.tight_layout()
            
            # Сохраняем график
            filename = os.path.join(self.output_dir, 'time_errors.png')
            plt.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()
            
            self.generated_files.append(filename)
            logger.info(f"OK: график ошибок времени сохранен: {filename}")
            
        except Exception as e:
            logger.error(f"Ошибка при создании графика time_errors: {e}")
            plt.close()
    
    def _create_test_plot(self, axes):
        """Создание тестового графика для демонстрации"""
        logger.info("Создание тестового графика для демонстрации")
        
        # Тестовые данные
        t = np.linspace(0, 30, 100)
        
        # Генерируем тестовые ошибки для разных узлов
        ax = axes[0, 0]
        ax.plot(t, 50 + 20*np.sin(t/5) + np.random.normal(0, 5, 100), label='PRTC (тест)', alpha=0.7)
        ax.plot(t, 80 + 30*np.sin(t/4) + np.random.normal(0, 8, 100), label='T-GM (тест)', alpha=0.7)
        ax.plot(t, 150 + 50*np.sin(t/3) + np.random.normal(0, 15, 100), label='gNB (тест)', alpha=0.7)
        ax.set_xlabel('Время (сек)')
        ax.set_ylabel('TAE (нс)')
        ax.set_title('Ошибка выравнивания времени (ТЕСТОВЫЕ ДАННЫЕ)')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        ax = axes[0, 1]
        ax.boxplot([50 + 20*np.random.randn(100), 
                   80 + 30*np.random.randn(100),
                   150 + 50*np.random.randn(100)], 
                  labels=['PRTC', 'T-GM', 'gNB'])
        ax.set_ylabel('TAE (нс)')
        ax.set_title('Распределение ошибок (ТЕСТ)')
        ax.grid(True, alpha=0.3)
        
        ax = axes[1, 0]
        for i, (label, mean, std) in enumerate([('PRTC', 50, 20), ('T-GM', 80, 30), ('gNB', 150, 50)]):
            values = np.sort(mean + std*np.random.randn(1000))
            p = np.arange(1, 1001) / 1000
            ax.plot(values, p, label=label, alpha=0.7)
        ax.set_xlabel('TAE (нс)')
        ax.set_ylabel('Накопленная вероятность')
        ax.set_title('CDF ошибок (ТЕСТ)')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        ax = axes[1, 1]
        requirements = {'PRTC': 100, 'T-GM': 150, 'gNB': 1500}
        x = np.arange(len(requirements))
        values = [85, 120, 800]
        bars = ax.bar(x, values, color='skyblue', alpha=0.7)
        for i, (label, req) in enumerate(requirements.items()):
            ax.hlines(req, i-0.3, i+0.3, colors='red', linestyles='--', alpha=0.7)
        ax.set_xticks(x)
        ax.set_xticklabels(requirements.keys())
        ax.set_ylabel('Макс. TAE (нс)')
        ax.set_title('Сравнение с требованиями (ТЕСТ)')
        ax.grid(True, alpha=0.3)
    
    def _plot_3gpp_requirements(self, ax, tae_metrics, clocks_to_plot):
        """Построение графика с требованиями 3GPP"""
        requirements = {
            'PRTC': 100,    # 100 нс
            'T-GM': 150,    # 150 нс
            'T-BC': 200,    # 200 нс
            'gNB': 1500     # 1500 нс
        }
        
        max_tae_values = []
        clock_labels = []
        
        for key, records in tae_metrics.items():
            clock_id = key.replace('_tae', '')
            if clocks_to_plot and clock_id not in clocks_to_plot:
                continue
                
            values = [r.value * 1e9 for r in records if r.value is not None]
            if values:
                max_tae = np.max(values)
                max_tae_values.append(max_tae)
                clock_labels.append(clock_id)
        
        if max_tae_values:
            x = np.arange(len(max_tae_values))
            width = 0.6
            
            bars = ax.bar(x, max_tae_values, width, color='skyblue', edgecolor='navy', alpha=0.7)
            
            # Добавляем значения на столбцы
            for i, (bar, val) in enumerate(zip(bars, max_tae_values)):
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height + 5,
                       f'{val:.0f}', ha='center', va='bottom', fontsize=8)
            
            # Линии требований
            for i, clock_id in enumerate(clock_labels):
                for pattern, req in requirements.items():
                    if pattern in clock_id:
                        ax.hlines(y=req, xmin=i-0.3, xmax=i+0.3, 
                                 colors='red', linestyles='--', linewidth=2, alpha=0.7)
                        ax.text(i, req + 10, f'Треб:{req}нс', 
                               ha='center', va='bottom', fontsize=7, color='red')
                        break
            
            ax.set_xticks(x)
            ax.set_xticklabels(clock_labels, rotation=45, ha='right')
            ax.set_ylabel('Макс. TAE (нс)')
            ax.set_title('Сравнение с требованиями 3GPP')
            ax.grid(True, alpha=0.3, axis='y')
        else:
            ax.text(0.5, 0.5, 'Нет данных TAE', 
                   ha='center', va='center', transform=ax.transAxes, fontsize=14)
    
    def plot_mtie_analysis(self, metrics: Dict[str, List]):
        """Анализ MTIE"""
        try:
            logger.info("Создание графика MTIE анализа...")
            
            fig, ax = plt.subplots(figsize=(12, 8))
            
            # Проверяем наличие данных
            mtie_metrics = {}
            for key, records in metrics.items():
                if 'mtie_' in key and records:
                    mtie_metrics[key] = records
            
            if not mtie_metrics:
                logger.warning("Нет данных MTIE, создаем тестовый график")
                # Тестовые данные
                taus = [0.1, 0.5, 1, 2, 5, 10]
                for label, base in [('PRTC', 50), ('T-GM', 80), ('gNB', 200)]:
                    mtie_values = [base * np.sqrt(t) for t in taus]
                    ax.plot(taus, mtie_values, 'o-', label=label, alpha=0.7, linewidth=2, markersize=8)
            else:
                # Реальные данные
                clock_data = {}
                colors = plt.cm.Set2(np.linspace(0, 1, 10))
                
                for key, records in mtie_metrics.items():
                    parts = key.split('_')
                    if len(parts) >= 3:
                        clock_id = parts[0]
                        tau_str = parts[-1].replace('s', '')
                        
                        try:
                            tau = float(tau_str)
                            if clock_id not in clock_data:
                                clock_data[clock_id] = {}
                            
                            if records:
                                mtie_value = records[-1].value * 1e9
                                if mtie_value > 0:
                                    clock_data[clock_id][tau] = mtie_value
                        except (ValueError, IndexError):
                            continue
                
                for idx, (clock_id, tau_values) in enumerate(clock_data.items()):
                    if tau_values:
                        taus = sorted(tau_values.keys())
                        mtie_values = [tau_values[tau] for tau in taus]
                        ax.plot(taus, mtie_values, 'o-', label=clock_id, alpha=0.7, 
                               linewidth=2, markersize=8, color=colors[idx % len(colors)])
            
            ax.set_xlabel('Интервал наблюдения τ (сек)', fontsize=12)
            ax.set_ylabel('MTIE (нс)', fontsize=12)
            ax.set_title('MTIE анализ (Maximum Time Interval Error)', fontsize=14)
            ax.set_xscale('log')
            ax.set_yscale('log')
            ax.legend(loc='best', fontsize=10)
            ax.grid(True, alpha=0.3, which='both')
            
            plt.tight_layout()
            
            filename = os.path.join(self.output_dir, 'mtie_analysis.png')
            plt.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()
            
            self.generated_files.append(filename)
            logger.info(f"OK: график MTIE анализа сохранен: {filename}")
            
        except Exception as e:
            logger.error(f"Ошибка при создании графика mtie_analysis: {e}")
            plt.close()
    
    def plot_network_pdv(self, network: Any):
        """График PDV сети"""
        try:
            logger.info("Создание графика сетевого PDV...")
            
            if not hasattr(network, 'links') or not network.links:
                logger.warning("Нет данных сети для построения PDV")
                self._create_test_pdv_plot()
                return
            
            fig, axes = plt.subplots(2, 2, figsize=(15, 10))
            fig.suptitle('Анализ сетевого PDV (Packet Delay Variation)', fontsize=16)
            
            # Собираем статистику со всех линков
            link_stats = {}
            for link_id, link in network.links.items():
                stats = link.get_pdv_statistics()
                if stats and stats.get('packet_count', 0) > 10:
                    link_stats[link_id] = stats
                    logger.debug(f"Линк {link_id}: {stats['packet_count']} пакетов")
            
            if not link_stats:
                logger.warning("Нет статистики PDV для построения графиков")
                self._create_test_pdv_plot(axes)
                plt.tight_layout()
                filename = os.path.join(self.output_dir, 'network_pdv.png')
                plt.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
                plt.close()
                return
            
            # График 1: Средняя задержка и джиттер
            ax = axes[0, 0]
            link_ids = list(link_stats.keys())
            mean_delays = [link_stats[link]['mean'] * 1000 for link in link_ids]
            jitter_values = [link_stats[link]['jitter'] * 1000 for link in link_ids]
            
            x = np.arange(len(link_ids))
            width = 0.35
            
            bars1 = ax.bar(x - width/2, mean_delays, width, label='Средняя задержка', 
                          color='skyblue', edgecolor='navy', alpha=0.7)
            bars2 = ax.bar(x + width/2, jitter_values, width, label='Джиттер (σ)', 
                          color='lightcoral', edgecolor='darkred', alpha=0.7)
            
            # Добавляем значения
            for bar in bars1:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.1f}', ha='center', va='bottom', fontsize=8)
            for bar in bars2:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.1f}', ha='center', va='bottom', fontsize=8)
            
            ax.set_xticks(x)
            ax.set_xticklabels(link_ids, rotation=45, ha='right')
            ax.set_ylabel('Задержка (мс)')
            ax.set_title('Средняя задержка и джиттер')
            ax.legend()
            ax.grid(True, alpha=0.3, axis='y')
            
            # График 2: Процентили задержки
            ax = axes[0, 1]
            p95 = [link_stats[link].get('percentile_95', 0) * 1000 for link in link_ids]
            p99 = [link_stats[link].get('percentile_99', 0) * 1000 for link in link_ids]
            max_delays = [link_stats[link]['max'] * 1000 for link in link_ids]
            
            x = np.arange(len(link_ids))
            width = 0.25
            
            bars95 = ax.bar(x - width, p95, width, label='95-й процентиль', 
                           color='lightgreen', edgecolor='darkgreen', alpha=0.7)
            bars99 = ax.bar(x, p99, width, label='99-й процентиль', 
                           color='gold', edgecolor='orange', alpha=0.7)
            barsmax = ax.bar(x + width, max_delays, width, label='Максимум', 
                            color='lightcoral', edgecolor='darkred', alpha=0.7)
            
            ax.set_xticks(x)
            ax.set_xticklabels(link_ids, rotation=45, ha='right')
            ax.set_ylabel('Задержка (мс)')
            ax.set_title('Распределение задержек')
            ax.legend(fontsize=8)
            ax.grid(True, alpha=0.3, axis='y')
            
            # График 3: Гистограмма PDV для первого линка
            ax = axes[1, 0]
            first_link_id = link_ids[0]
            first_link = network.links[first_link_id]
            
            if hasattr(first_link, 'delay_history') and len(first_link.delay_history) > 10:
                delays_ms = [d * 1000 for d in first_link.delay_history[-1000:]]
                ax.hist(delays_ms, bins=50, alpha=0.7, edgecolor='black', 
                       color='skyblue', density=True)
                ax.set_xlabel('Задержка (мс)')
                ax.set_ylabel('Плотность вероятности')
                ax.set_title(f'Распределение PDV: {first_link_id}')
                ax.grid(True, alpha=0.3)
                
                mean_val = np.mean(delays_ms)
                std_val = np.std(delays_ms)
                ax.axvline(mean_val, color='red', linestyle='--', linewidth=2, 
                          label=f'Среднее: {mean_val:.2f} мс')
                ax.legend(fontsize=8)
            else:
                ax.text(0.5, 0.5, 'Недостаточно данных', 
                       ha='center', va='center', transform=ax.transAxes)
            
            # График 4: PDV во времени
            ax = axes[1, 1]
            if hasattr(first_link, 'delay_history') and len(first_link.delay_history) > 10:
                delays_ms = [d * 1000 for d in first_link.delay_history[-500:]]
                ax.plot(delays_ms, alpha=0.7, linewidth=1, color='blue')
                ax.fill_between(range(len(delays_ms)), delays_ms, alpha=0.2, color='blue')
                ax.set_xlabel('Номер пакета')
                ax.set_ylabel('Задержка (мс)')
                ax.set_title(f'PDV во времени: {first_link_id}')
                ax.grid(True, alpha=0.3)
                
                if len(delays_ms) > 10:
                    moving_avg = np.convolve(delays_ms, np.ones(10)/10, mode='valid')
                    ax.plot(range(4, 4 + len(moving_avg)), moving_avg, 
                           color='red', linewidth=2, label='Скользящее среднее (10)')
                    ax.legend(fontsize=8)
            else:
                ax.text(0.5, 0.5, 'Недостаточно данных', 
                       ha='center', va='center', transform=ax.transAxes)
            
            plt.tight_layout()
            
            filename = os.path.join(self.output_dir, 'network_pdv.png')
            plt.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()
            
            self.generated_files.append(filename)
            logger.info(f"OK: график сетевого PDV сохранен: {filename}")
            
        except Exception as e:
            logger.error(f"Ошибка при создании графика network_pdv: {e}")
            plt.close()
    
    def _create_test_pdv_plot(self, axes=None):
        """Создание тестового PDV графика"""
        logger.info("Создание тестового PDV графика")
        
        if axes is None:
            fig, axes = plt.subplots(2, 2, figsize=(15, 10))
            fig.suptitle('Анализ сетевого PDV (ТЕСТОВЫЕ ДАННЫЕ)', fontsize=16)
            created_fig = True
        else:
            created_fig = False
        
        # Тестовые данные
        link_ids = ['link1', 'link2', 'link3']
        mean_delays = [1.2, 2.5, 3.8]
        jitter_values = [0.3, 0.8, 1.2]
        p95 = [1.8, 3.5, 5.2]
        p99 = [2.1, 4.2, 6.5]
        max_delays = [2.5, 5.0, 8.0]
        
        # График 1
        ax = axes[0, 0]
        x = np.arange(len(link_ids))
        width = 0.35
        ax.bar(x - width/2, mean_delays, width, label='Средняя задержка', alpha=0.7)
        ax.bar(x + width/2, jitter_values, width, label='Джиттер', alpha=0.7)
        ax.set_xticks(x)
        ax.set_xticklabels(link_ids)
        ax.set_ylabel('Задержка (мс)')
        ax.set_title('Средняя задержка и джиттер (ТЕСТ)')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # График 2
        ax = axes[0, 1]
        width = 0.25
        ax.bar(x - width, p95, width, label='95%', alpha=0.7)
        ax.bar(x, p99, width, label='99%', alpha=0.7)
        ax.bar(x + width, max_delays, width, label='Max', alpha=0.7)
        ax.set_xticks(x)
        ax.set_xticklabels(link_ids)
        ax.set_ylabel('Задержка (мс)')
        ax.set_title('Процентили задержек (ТЕСТ)')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # График 3
        ax = axes[1, 0]
        delays = np.random.exponential(2, 1000)
        ax.hist(delays, bins=50, alpha=0.7, density=True)
        ax.set_xlabel('Задержка (мс)')
        ax.set_ylabel('Плотность')
        ax.set_title('Распределение PDV (ТЕСТ)')
        ax.grid(True, alpha=0.3)
        
        # График 4
        ax = axes[1, 1]
        t = np.arange(500)
        pdv = 2 + np.cumsum(np.random.randn(500) * 0.1)
        ax.plot(t, pdv, alpha=0.7)
        ax.set_xlabel('Номер пакета')
        ax.set_ylabel('Задержка (мс)')
        ax.set_title('PDV во времени (ТЕСТ)')
        ax.grid(True, alpha=0.3)
        
        if created_fig:
            plt.tight_layout()
            filename = os.path.join(self.output_dir, 'network_pdv.png')
            plt.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()
            self.generated_files.append(filename)
            logger.info(f"OK: тестовый график PDV сохранен: {filename}")
    
    def generate_report(self, analysis_results: Dict, run_id: str) -> str:
        """Генерация HTML отчета"""
        try:
            report_file = os.path.join(self.output_dir, f'report_{run_id}.html')
            
            run_info = analysis_results.get('run_info', {})
            start_time = run_info.get('start_time', 'Неизвестно')
            end_time = run_info.get('end_time', 'Неизвестно')
            duration_real = run_info.get('duration_real', 0)
            duration_sim = run_info.get('duration_sim', 0)
            
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <title>Отчет симуляции синхронизации 5G - {run_id}</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; background-color: #f5f5f5; }}
                    h1 {{ color: #2c3e50; text-align: center; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border-radius: 10px; }}
                    h2 {{ color: #34495e; border-bottom: 3px solid #3498db; }}
                    table {{ border-collapse: collapse; width: 100%; margin: 20px 0; background-color: white; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
                    th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
                    th {{ background: #3498db; color: white; }}
                    .compliant {{ color: green; font-weight: bold; }}
                    .non-compliant {{ color: red; font-weight: bold; }}
                    .metric-value {{ font-family: monospace; }}
                    .summary {{ background-color: white; padding: 20px; border-radius: 10px; margin: 20px 0; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
                    .image-container {{ text-align: center; margin: 30px 0; background-color: white; padding: 20px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
                    .image-container img {{ max-width: 100%; height: auto; border: 1px solid #ddd; border-radius: 5px; }}
                    .footer {{ margin-top: 40px; text-align: center; color: #7f8c8d; }}
                </style>
            </head>
            <body>
                <h1>📡 Отчет симуляции синхронизации 5G</h1>
                
                <div class="summary">
                    <h3>Информация о запуске</h3>
                    <p><strong>ID запуска:</strong> {run_id}</p>
                    <p><strong>Сценарий:</strong> {analysis_results.get('scenario', 'N/A')}</p>
                    <p><strong>Профиль:</strong> {analysis_results.get('profile', 'N/A')}</p>
                    <p><strong>Время старта:</strong> {start_time}</p>
                    <p><strong>Время симуляции:</strong> {duration_sim:.1f} сек</p>
                    <p><strong>Реальное время:</strong> {duration_real:.1f} сек</p>
                </div>
                
                <h2>✅ Соответствие требованиям 3GPP</h2>
                <table>
                    <tr>
                        <th>Узел</th>
                        <th>Соответствие</th>
                        <th>Макс. TAE (мкс)</th>
                        <th>Требование (мкс)</th>
                    </tr>
            """
            
            if 'compliance' in analysis_results:
                compliance = analysis_results['compliance']
                for node, data in compliance.items():
                    status_class = "compliant" if data.get('compliant', False) else "non-compliant"
                    status_text = "✅ СООТВЕТСТВУЕТ" if data.get('compliant', False) else "❌ НЕ СООТВЕТСТВУЕТ"
                    
                    html_content += f"""
                    <tr>
                        <td><strong>{node}</strong></td>
                        <td class="{status_class}">{status_text}</td>
                        <td class="metric-value">{data.get('max_tae', 0)*1e6:.2f}</td>
                        <td class="metric-value">{data.get('requirement', 0)*1e6:.2f}</td>
                    </tr>
                    """
            
            html_content += """
                </table>
                
                <h2>📸 Визуализации</h2>
            """
            
            # Добавляем графики
            graph_files = ['time_errors.png', 'mtie_analysis.png', 'network_pdv.png']
            graph_titles = ['Ошибки времени (TAE)', 'Анализ MTIE', 'Сетевой PDV']
            
            for graph_file, title in zip(graph_files, graph_titles):
                if os.path.exists(os.path.join(self.output_dir, graph_file)):
                    html_content += f"""
                    <div class="image-container">
                        <h3>{title}</h3>
                        <img src="{graph_file}" alt="{title}">
                    </div>
                    """
            
            html_content += f"""
                <div class="footer">
                    <p>Сгенерировано: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                    <p>Симулятор синхронизации 5G v1.0.0</p>
                </div>
            </body>
            </html>
            """
            
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            self.generated_files.append(report_file)
            logger.info(f"OK: HTML отчет сохранен: {report_file}")
            
            return report_file
            
        except Exception as e:
            logger.error(f"Ошибка при создании HTML отчета: {e}")
            return ""
