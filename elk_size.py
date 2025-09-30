import math
import json
from typing import Dict, Optional, Union
from dataclasses import dataclass
from enum import Enum

class DataType(Enum):
    """Tipos de datos soportados"""
    LOGS = "logs"
    METRICS = "metrics"
    APM = "apm"
    UPTIME = "uptime"

@dataclass
class ELKConfig:
    """Configuración para cálculos ELK"""
    # Storage
    storage_overhead: float = 1.2  # 20% overhead para réplicas e índices
    storage_safety_margin: float = 1.2  # 20% margen de seguridad
    
    # RAM
    ram_heap_ratio: float = 2.0  # RAM total = heap * 2
    heap_per_gb_data: float = 1/20  # 1GB heap por cada 20GB de datos
    max_heap_gb: float = 31.0  # Máximo heap por nodo
    
    # CPU
    cpu_per_gb_day: float = 1/25  # 1 core por cada 25GB/día
    min_cpu_cores: int = 2
    
    # Cluster
    min_nodes: int = 3  # Mínimo para HA
    max_storage_per_node_gb: float = 1000  # 1TB por nodo máximo
    
    # Logstash
    logstash_base_ram_gb: float = 4.0
    logstash_ram_per_1k_events: float = 1.0
    logstash_base_cpu: int = 2
    logstash_cpu_per_2k_events: int = 1
    logstash_max_events_per_instance: int = 8000
    
    # Kibana
    kibana_ram_gb: float = 4.0
    kibana_cpu_cores: int = 2
    kibana_users_per_instance: int = 50
    
    # Network (estimaciones)
    network_overhead_factor: float = 1.1  # 10% overhead de red
    avg_event_size_bytes: int = 1024  # 1KB por evento promedio

class ELKCalculator:
    def __init__(self, config: Optional[ELKConfig] = None):
        self.config = config or ELKConfig()
        
    def _validate_inputs(self, daily_gb: float, retention_days: int, 
                        events_per_second: Optional[float] = None,
                        concurrent_users: int = 1, data_type: DataType = DataType.LOGS):
        """Valida los parámetros de entrada"""
        if daily_gb <= 0:
            raise ValueError("daily_gb debe ser mayor a 0")
        if retention_days <= 0:
            raise ValueError("retention_days debe ser mayor a 0")
        if events_per_second is not None and events_per_second < 0:
            raise ValueError("events_per_second no puede ser negativo")
        if concurrent_users < 1:
            raise ValueError("concurrent_users debe ser al menos 1")
        if not isinstance(data_type, DataType):
            raise ValueError(f"data_type debe ser uno de: {[dt.value for dt in DataType]}")
    
    def _get_data_type_multipliers(self, data_type: DataType) -> Dict[str, float]:
        """Obtiene multiplicadores específicos por tipo de datos"""
        multipliers = {
            DataType.LOGS: {"storage": 1.0, "ram": 1.0, "cpu": 1.0, "events_per_gb": 1_000_000},
            DataType.METRICS: {"storage": 0.3, "ram": 0.5, "cpu": 0.7, "events_per_gb": 10_000},
            DataType.APM: {"storage": 0.5, "ram": 0.8, "cpu": 0.9, "events_per_gb": 500_000},
            DataType.UPTIME: {"storage": 0.1, "ram": 0.3, "cpu": 0.4, "events_per_gb": 1_000}
        }
        return multipliers[data_type]
        
    def calculate_elasticsearch(self, daily_gb: float, retention_days: int, 
                              num_nodes: Optional[int] = None, 
                              data_type: DataType = DataType.LOGS) -> Dict:
        """Calcula recursos para Elasticsearch"""
        
        # Validar entradas
        self._validate_inputs(daily_gb, retention_days, data_type=data_type)
        
        # Obtener multiplicadores por tipo de datos
        multipliers = self._get_data_type_multipliers(data_type)
        
        # Cálculo de storage con multiplicadores por tipo de datos
        total_raw_data = daily_gb * retention_days * multipliers["storage"]
        total_with_overhead = total_raw_data * self.config.storage_overhead
        
        # Determinar número de nodos si no se especifica
        if num_nodes is None:
            num_nodes = max(self.config.min_nodes, 
                          math.ceil(total_with_overhead / self.config.max_storage_per_node_gb))
        
        storage_per_node = (total_with_overhead / num_nodes) * self.config.storage_safety_margin
        
        # Cálculo de RAM con multiplicadores
        data_per_node = total_with_overhead / num_nodes
        heap_per_node = data_per_node * self.config.heap_per_gb_data * multipliers["ram"]
        heap_per_node = min(heap_per_node, self.config.max_heap_gb)
        ram_per_node = heap_per_node * self.config.ram_heap_ratio
        
        # Cálculo de CPU con multiplicadores
        daily_data_per_node = daily_gb / num_nodes
        cpu_per_node = max(self.config.min_cpu_cores, 
                          math.ceil(daily_data_per_node * self.config.cpu_per_gb_day * multipliers["cpu"]))
        
        # Cálculo de red (estimación)
        events_per_second = self._estimate_events_per_second(daily_gb, data_type)
        network_bandwidth_mbps = self._calculate_network_bandwidth(events_per_second, num_nodes)
        
        return {
            'nodes': num_nodes,
            'storage_gb_per_node': math.ceil(storage_per_node),
            'ram_gb_per_node': math.ceil(ram_per_node),
            'cpu_cores_per_node': cpu_per_node,
            'total_storage_gb': math.ceil(total_with_overhead),
            'total_ram_gb': math.ceil(ram_per_node * num_nodes),
            'total_cpu_cores': cpu_per_node * num_nodes,
            'network_bandwidth_mbps_per_node': network_bandwidth_mbps,
            'total_network_bandwidth_mbps': network_bandwidth_mbps * num_nodes,
            'data_type': data_type.value,
            'heap_gb_per_node': heap_per_node
        }
    
    def _estimate_events_per_second(self, daily_gb: float, data_type: DataType) -> float:
        """Estima eventos por segundo basado en tipo de datos"""
        multipliers = self._get_data_type_multipliers(data_type)
        total_events_day = daily_gb * multipliers["events_per_gb"]
        return total_events_day / 86400  # 86400 segundos en un día
    
    def _calculate_network_bandwidth(self, events_per_second: float, num_nodes: int) -> float:
        """Calcula ancho de banda de red necesario por nodo"""
        events_per_node_per_second = events_per_second / num_nodes
        bytes_per_second = events_per_node_per_second * self.config.avg_event_size_bytes
        # Aplicar overhead de red y convertir a Mbps
        mbps = (bytes_per_second * self.config.network_overhead_factor * 8) / (1024 * 1024)
        return round(mbps, 2)
    
    def calculate_logstash(self, events_per_second: float, data_type: DataType = DataType.LOGS) -> Dict:
        """Calcula recursos para Logstash"""
        
        if events_per_second < 0:
            raise ValueError("events_per_second no puede ser negativo")
        
        # Obtener multiplicadores por tipo de datos
        multipliers = self._get_data_type_multipliers(data_type)
        
        # RAM: base + escalado por eventos/segundo con multiplicadores
        ram_gb = (self.config.logstash_base_ram_gb + 
                 math.ceil(events_per_second / 1000) * self.config.logstash_ram_per_1k_events * multipliers["ram"])
        
        # CPU: base + escalado por eventos/segundo con multiplicadores
        cpu_cores = (self.config.logstash_base_cpu + 
                    math.ceil(events_per_second / 2000) * self.config.logstash_cpu_per_2k_events * multipliers["cpu"])
        
        # Número de instancias (máximo eventos/segundo por instancia)
        max_events_per_instance = self.config.logstash_max_events_per_instance * multipliers["cpu"]
        instances = max(1, math.ceil(events_per_second / max_events_per_instance))
        
        return {
            'instances': instances,
            'ram_gb_per_instance': ram_gb,
            'cpu_cores_per_instance': cpu_cores,
            'total_ram_gb': ram_gb * instances,
            'total_cpu_cores': cpu_cores * instances,
            'events_per_second': events_per_second,
            'data_type': data_type.value,
            'max_events_per_instance': max_events_per_instance
        }
    
    def calculate_kibana(self, concurrent_users: int = 10) -> Dict:
        """Calcula recursos para Kibana"""
        
        if concurrent_users < 1:
            raise ValueError("concurrent_users debe ser al menos 1")
        
        # Kibana escala poco, recursos fijos con margen para usuarios
        instances = max(1, math.ceil(concurrent_users / self.config.kibana_users_per_instance))
        
        return {
            'instances': instances,
            'ram_gb_per_instance': self.config.kibana_ram_gb,
            'cpu_cores_per_instance': self.config.kibana_cpu_cores,
            'total_ram_gb': self.config.kibana_ram_gb * instances,
            'total_cpu_cores': self.config.kibana_cpu_cores * instances,
            'concurrent_users': concurrent_users,
            'users_per_instance': self.config.kibana_users_per_instance
        }
    
    def calculate_full_stack(self, daily_gb: float, retention_days: int, 
                           events_per_second: Optional[float] = None, 
                           concurrent_users: int = 10,
                           data_type: DataType = DataType.LOGS,
                           num_nodes: Optional[int] = None) -> Dict:
        """Calcula recursos para todo el stack ELK"""
        
        # Validar entradas
        self._validate_inputs(daily_gb, retention_days, events_per_second, concurrent_users, data_type)
        
        # Estimar eventos/segundo si no se proporciona
        if events_per_second is None:
            events_per_second = self._estimate_events_per_second(daily_gb, data_type)
        
        # Calcular recursos para cada componente
        elasticsearch = self.calculate_elasticsearch(daily_gb, retention_days, num_nodes, data_type)
        logstash = self.calculate_logstash(events_per_second, data_type)
        kibana = self.calculate_kibana(concurrent_users)
        
        # Calcular totales
        total_resources = {
            'total_ram_gb': elasticsearch['total_ram_gb'] + logstash['total_ram_gb'] + kibana['total_ram_gb'],
            'total_cpu_cores': elasticsearch['total_cpu_cores'] + logstash['total_cpu_cores'] + kibana['total_cpu_cores'],
            'total_storage_gb': elasticsearch['total_storage_gb'],
            'total_network_bandwidth_mbps': elasticsearch.get('total_network_bandwidth_mbps', 0),
            'total_instances': elasticsearch['nodes'] + logstash['instances'] + kibana['instances']
        }
        
        # Calcular costos estimados (valores aproximados)
        cost_estimates = self._calculate_cost_estimates(total_resources)
        
        return {
            'elasticsearch': elasticsearch,
            'logstash': logstash,
            'kibana': kibana,
            'totals': total_resources,
            'cost_estimates': cost_estimates,
            'input_parameters': {
                'daily_gb': daily_gb,
                'retention_days': retention_days,
                'events_per_second': events_per_second,
                'concurrent_users': concurrent_users,
                'data_type': data_type.value,
                'num_nodes': num_nodes
            }
        }
    
    def _calculate_cost_estimates(self, total_resources: Dict) -> Dict:
        """Calcula estimaciones de costos (valores aproximados)"""
        # Precios aproximados mensuales (pueden variar según proveedor)
        ram_cost_per_gb_month = 15  # USD
        cpu_cost_per_core_month = 25  # USD
        storage_cost_per_gb_month = 0.1  # USD
        network_cost_per_mbps_month = 5  # USD
        
        return {
            'ram_cost_usd_month': total_resources['total_ram_gb'] * ram_cost_per_gb_month,
            'cpu_cost_usd_month': total_resources['total_cpu_cores'] * cpu_cost_per_core_month,
            'storage_cost_usd_month': total_resources['total_storage_gb'] * storage_cost_per_gb_month,
            'network_cost_usd_month': total_resources.get('total_network_bandwidth_mbps', 0) * network_cost_per_mbps_month,
            'total_estimated_cost_usd_month': (
                total_resources['total_ram_gb'] * ram_cost_per_gb_month +
                total_resources['total_cpu_cores'] * cpu_cost_per_core_month +
                total_resources['total_storage_gb'] * storage_cost_per_gb_month +
                total_resources.get('total_network_bandwidth_mbps', 0) * network_cost_per_mbps_month
            )
        }
    
    def print_results(self, results: Dict):
        """Imprime los resultados de forma legible"""
        
        # Obtener parámetros de entrada
        params = results.get('input_parameters', {})
        data_type = params.get('data_type', 'logs')
        
        print("=" * 70)
        print("🔍 CALCULADORA ELK - RESULTADOS DETALLADOS")
        print("=" * 70)
        
        print(f"\n📋 PARÁMETROS DE ENTRADA:")
        print(f"  • Datos diarios: {params.get('daily_gb', 'N/A')} GB")
        print(f"  • Días de retención: {params.get('retention_days', 'N/A')}")
        print(f"  • Tipo de datos: {data_type.upper()}")
        print(f"  • Usuarios concurrentes: {params.get('concurrent_users', 'N/A')}")
        print(f"  • Eventos/segundo: {params.get('events_per_second', 'N/A'):,.0f}")
        if params.get('num_nodes'):
            print(f"  • Nodos especificados: {params['num_nodes']}")
        
        print(f"\n📊 ELASTICSEARCH:")
        es = results['elasticsearch']
        print(f"  • Nodos: {es['nodes']}")
        print(f"  • Storage por nodo: {es['storage_gb_per_node']:,} GB")
        print(f"  • RAM por nodo: {es['ram_gb_per_node']} GB")
        print(f"  • Heap por nodo: {es.get('heap_gb_per_node', 0):.1f} GB")
        print(f"  • CPU por nodo: {es['cpu_cores_per_node']} cores")
        print(f"  • Total storage: {es['total_storage_gb']:,} GB")
        if 'network_bandwidth_mbps_per_node' in es:
            print(f"  • Ancho de banda por nodo: {es['network_bandwidth_mbps_per_node']} Mbps")
        
        print(f"\n🔄 LOGSTASH:")
        ls = results['logstash']
        print(f"  • Instancias: {ls['instances']}")
        print(f"  • RAM por instancia: {ls['ram_gb_per_instance']} GB")
        print(f"  • CPU por instancia: {ls['cpu_cores_per_instance']} cores")
        print(f"  • Máx eventos/instancia: {ls.get('max_events_per_instance', 'N/A'):,.0f}")
        
        print(f"\n📈 KIBANA:")
        kb = results['kibana']
        print(f"  • Instancias: {kb['instances']}")
        print(f"  • RAM por instancia: {kb['ram_gb_per_instance']} GB")
        print(f"  • CPU por instancia: {kb['cpu_cores_per_instance']} cores")
        print(f"  • Usuarios por instancia: {kb.get('users_per_instance', 'N/A')}")
        
        print(f"\n💰 TOTALES DEL CLUSTER:")
        totals = results['totals']
        print(f"  • RAM total: {totals['total_ram_gb']} GB")
        print(f"  • CPU total: {totals['total_cpu_cores']} cores")
        print(f"  • Storage total: {totals['total_storage_gb']:,} GB")
        print(f"  • Instancias totales: {totals.get('total_instances', 'N/A')}")
        if 'total_network_bandwidth_mbps' in totals:
            print(f"  • Ancho de banda total: {totals['total_network_bandwidth_mbps']} Mbps")
        
        # Mostrar estimaciones de costos
        if 'cost_estimates' in results:
            print(f"\n💵 ESTIMACIÓN DE COSTOS MENSUALES (USD):")
            costs = results['cost_estimates']
            print(f"  • RAM: ${costs['ram_cost_usd_month']:,.2f}")
            print(f"  • CPU: ${costs['cpu_cost_usd_month']:,.2f}")
            print(f"  • Storage: ${costs['storage_cost_usd_month']:,.2f}")
            if costs.get('network_cost_usd_month', 0) > 0:
                print(f"  • Red: ${costs['network_cost_usd_month']:,.2f}")
            print(f"  • TOTAL ESTIMADO: ${costs['total_estimated_cost_usd_month']:,.2f}")
        
        print("=" * 70)
    
    def export_to_json(self, results: Dict, filename: str = "elk_calculation_results.json") -> str:
        """Exporta los resultados a un archivo JSON"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            return f"Resultados exportados a: {filename}"
        except Exception as e:
            return f"Error al exportar: {str(e)}"
    
    def load_config_from_file(self, config_file: str) -> ELKConfig:
        """Carga configuración desde un archivo JSON"""
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            return ELKConfig(**config_data)
        except Exception as e:
            raise ValueError(f"Error al cargar configuración: {str(e)}")
    
    def save_config_to_file(self, config: ELKConfig, config_file: str = "elk_config.json") -> str:
        """Guarda la configuración actual a un archivo JSON"""
        try:
            config_dict = {
                'storage_overhead': config.storage_overhead,
                'storage_safety_margin': config.storage_safety_margin,
                'ram_heap_ratio': config.ram_heap_ratio,
                'heap_per_gb_data': config.heap_per_gb_data,
                'max_heap_gb': config.max_heap_gb,
                'cpu_per_gb_day': config.cpu_per_gb_day,
                'min_cpu_cores': config.min_cpu_cores,
                'min_nodes': config.min_nodes,
                'max_storage_per_node_gb': config.max_storage_per_node_gb,
                'logstash_base_ram_gb': config.logstash_base_ram_gb,
                'logstash_ram_per_1k_events': config.logstash_ram_per_1k_events,
                'logstash_base_cpu': config.logstash_base_cpu,
                'logstash_cpu_per_2k_events': config.logstash_cpu_per_2k_events,
                'logstash_max_events_per_instance': config.logstash_max_events_per_instance,
                'kibana_ram_gb': config.kibana_ram_gb,
                'kibana_cpu_cores': config.kibana_cpu_cores,
                'kibana_users_per_instance': config.kibana_users_per_instance,
                'network_overhead_factor': config.network_overhead_factor,
                'avg_event_size_bytes': config.avg_event_size_bytes
            }
            
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config_dict, f, indent=2, ensure_ascii=False)
            return f"Configuración guardada en: {config_file}"
        except Exception as e:
            return f"Error al guardar configuración: {str(e)}"

# Ejemplos de uso
if __name__ == "__main__":
    calculator = ELKCalculator()
    
    print("🚀 EJEMPLOS DE USO - CALCULADORA ELK REFACTORIZADA")
    print("=" * 70)
    
    # Ejemplo 1: Logs tradicionales (caso original)
    print("\n📝 EJEMPLO 1: LOGS - 100GB/día, 30 días retención")
    results1 = calculator.calculate_full_stack(
        daily_gb=100,
        retention_days=30,
        concurrent_users=20,
        data_type=DataType.LOGS
    )
    calculator.print_results(results1)
    
    # Ejemplo 2: Métricas (menor overhead)
    print("\n📊 EJEMPLO 2: MÉTRICAS - 50GB/día, 90 días retención")
    results2 = calculator.calculate_full_stack(
        daily_gb=50,
        retention_days=90,
        concurrent_users=10,
        data_type=DataType.METRICS
    )
    calculator.print_results(results2)
    
    # Ejemplo 3: APM (monitoreo de aplicaciones)
    print("\n🔍 EJEMPLO 3: APM - 25GB/día, 14 días retención")
    results3 = calculator.calculate_full_stack(
        daily_gb=25,
        retention_days=14,
        concurrent_users=15,
        data_type=DataType.APM
    )
    calculator.print_results(results3)
    
    # Ejemplo 4: Caso pequeño con configuración personalizada
    print("\n⚙️ EJEMPLO 4: CONFIGURACIÓN PERSONALIZADA - 10GB/día, 7 días")
    
    # Crear configuración personalizada
    custom_config = ELKConfig(
        storage_overhead=1.3,  # 30% overhead
        storage_safety_margin=1.1,  # 10% margen
        min_nodes=2,  # Mínimo 2 nodos
        max_storage_per_node_gb=500  # 500GB por nodo máximo
    )
    
    calculator_custom = ELKCalculator(custom_config)
    results4 = calculator_custom.calculate_full_stack(
        daily_gb=10,
        retention_days=7,
        concurrent_users=5,
        data_type=DataType.LOGS,
        num_nodes=2  # Forzar 2 nodos
    )
    calculator_custom.print_results(results4)
    
    # Exportar resultados del último ejemplo
    print(f"\n💾 EXPORTANDO RESULTADOS...")
    export_result = calculator_custom.export_to_json(results4, "ejemplo_elk_results.json")
    print(export_result)
    
    # Guardar configuración personalizada
    config_result = calculator_custom.save_config_to_file(custom_config, "custom_elk_config.json")
    print(config_result)
    
    print("\n✅ TODOS LOS EJEMPLOS COMPLETADOS")
    print("=" * 70)