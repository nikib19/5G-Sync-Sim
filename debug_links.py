#!/usr/bin/env python3
"""
Отладка линков в топологии
"""
from models.network import NetworkTopology
from simulations.scenarios import ScenarioGenerator
import logging

# Отключаем лишние логи
logging.basicConfig(level=logging.WARNING)

def debug_links():
    """Проверка создания линков"""
    print("="*60)
    print("ОТЛАДКА ЛИНКОВ В ТОПОЛОГИИ")
    print("="*60)
    
    # Создаем сценарий
    generator = ScenarioGenerator()
    scenario = generator.generate('network_congestion')
    
    # Создаем топологию
    network = NetworkTopology()
    
    print("\n1. Добавление узлов:")
    for node_id, node_info in scenario['topology']['nodes'].items():
        network.add_node(node_id, node_info['type'])
        print(f"   - {node_id}")
    
    print("\n2. Добавление линков:")
    for link_id, link_info in scenario['topology']['links'].items():
        print(f"\n   Линк {link_id}:")
        print(f"     src: {link_info['src']}")
        print(f"     dst: {link_info['dst']}")
        print(f"     params: {link_info['params']}")
        
        network.add_link(
            link_id,
            link_info['src'],
            link_info['dst'],
            **link_info['params']
        )
    
    print("\n3. Созданные линки в сети:")
    for link_id, link in network.links.items():
        print(f"   {link_id}: {link.src_node} <-> {link.dst_node}")
    
    print("\n4. Проверка связи между узлами:")
    test_pairs = [
        ('PRTC', 'T-GM'),
        ('T-GM', 'T-BC1'),
        ('T-BC1', 'gNB1'),
        ('PRTC', 'gNB1'),
        ('T-GM', 'gNB2')
    ]
    
    for src, dst in test_pairs:
        print(f"\n   Тест: {src} -> {dst}")
        # Проверяем наличие маршрута
        if src in network.routing_tables and dst in network.routing_tables[src]:
            path = network.routing_tables[src][dst]
            if path:
                print(f"     ✅ Маршрут найден: {' -> '.join(path)}")
                
                # Пробуем отправить пакет
                delay, used_path = network.transmit_packet(src, dst, 1000, None)
                if delay > 0:
                    print(f"     ✅ Пакет доставлен: задержка {delay*1e3:.2f} мс")
                else:
                    print(f"     ❌ Пакет не доставлен")
            else:
                print(f"     ❌ Маршрут не найден")
        else:
            print(f"     ❌ Нет таблицы маршрутизации")
    
    print("\n5. Статистика после тестов:")
    stats = network.calculate_pdv_statistics()
    if stats:
        for link_id, link_stats in stats.items():
            print(f"   {link_id}: задержка={link_stats['mean']*1e3:.2f}мс, "
                  f"пакетов={link_stats['packet_count']}")
    else:
        print("   Нет статистики (мало пакетов)")
    
    print("\n" + "="*60)

if __name__ == "__main__":
    debug_links()
