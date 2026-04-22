5G Sync Simulator

Симулятор синхронизации времени для сетей 5G. Проект моделирует распространение PTP-синхронизации по транспортной сети, поведение часов разного класса и влияние сетевых искажений на точность временного выравнивания.

Что делает проект

- моделирует иерархию узлов `PRTC -> T-GM -> T-BC -> gNB`;
- поддерживает профили `G.8275.1` и `G.8275.2`;
- учитывает `PDV`, джиттер, асимметрию пути и фоновый трафик;
- моделирует часы с разными типами генераторов: `Cs`, `Rb`, `OCXO`, `TCXO`, `MEMS`;
- рассчитывает метрики `TAE`, `MTIE`, `TDEV`, `PTP offset`, `path delay`;
- проверяет соответствие требованиям 3GPP по `TAE`;
- сохраняет результаты в `JSON` и `CSV`, а также строит графики и HTML-отчет.


Установка

PowerShell

powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt


Linux / macOS

bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt


Запуск

Показать справку:

bash
python main.py --help


Запуск базового сценария:

bash
python main.py --scenario normal_operation --duration 60


Запуск с визуализацией:

bash
python main.py --scenario holdover_test --duration 120 --visualize


Запуск с профилем `G.8275.2`:

bash
python main.py --scenario network_congestion --duration 240 --profile G.8275.2


Запуск полного набора экспериментов для ВКР:

bash
python main.py --run-diploma-suite --visualize


Параметры CLI

- `--scenario` — имя сценария.
- `--duration` — длительность моделирования в секундах.
- `--profile` — профиль PTP: `G.8275.1` или `G.8275.2`.
- `--visualize` — построение графиков и HTML-отчета.

Доступные сценарии

- `normal_operation` — нормальная работа сети.
- `point_to_point` — базовый сценарий point-to-point.
- `gnss_loss` — потеря GNSS / опорного источника.
- `network_congestion` — высокая сетевая нагрузка.
- `pdv_exponential` — PDV с экспоненциальным распределением.
- `pdv_normal` — PDV с нормальным распределением.
- `pdv_deterministic` — PDV с детерминированным распределением.
- `asymmetry_test` — влияние асимметрии пути.
- `transit_chain` — накопление ошибки в цепочке транзитных часов.
- `holdover_test` — поведение часов в holdover.
- `oscillator_quality` — сравнение качества генераторов.

Результаты моделирования

Для каждого запуска создается отдельная директория в [results]

- `config.json` — параметры запуска и описание сценария;
- `results.json` — итоговая сводка по метрикам и соответствию требованиям;
- `metrics.csv` — экспорт собранных метрик;
- `time_errors.png` — графики ошибок времени;
- `mtie_analysis.png` — график MTIE;
- `network_pdv.png` — анализ сетевого PDV;
- `report_<run_id>.html` — HTML-отчет.

