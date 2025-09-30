#!/usr/bin/env python3
"""
Script para ejecutar la Calculadora ELK usando un archivo de configuración JSON.
Este script carga los parámetros desde config_ejemplo.json y ejecuta los cálculos.
"""

import json
import sys
from elk_size import ELKCalculator, ELKConfig, DataType

def cargar_configuracion(archivo_config="config_ejemplo.json"):
    """Carga la configuración desde el archivo JSON"""
    try:
        with open(archivo_config, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config
    except FileNotFoundError:
        print(f"❌ Error: No se encontró el archivo {archivo_config}")
        print("💡 Asegúrate de que el archivo de configuración existe en el directorio actual")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ Error al parsear el JSON: {e}")
        sys.exit(1)

def obtener_tipo_datos(tipo_str):
    """Convierte string a enum DataType"""
    tipo_map = {
        "logs": DataType.LOGS,
        "metrics": DataType.METRICS,
        "apm": DataType.APM,
        "uptime": DataType.UPTIME
    }
    
    if tipo_str not in tipo_map:
        raise ValueError(f"Tipo de datos '{tipo_str}' no válido. Opciones: {list(tipo_map.keys())}")
    
    return tipo_map[tipo_str]

def crear_config_avanzada(config_data):
    """Crea una configuración avanzada desde los datos del JSON"""
    if "configuracion_avanzada" not in config_data:
        return None
    
    adv_config = config_data["configuracion_avanzada"]
    
    return ELKConfig(
        # Storage
        storage_overhead=adv_config["storage"]["overhead_replicas_indices"]["valor"],
        storage_safety_margin=adv_config["storage"]["margen_seguridad"]["valor"],
        max_storage_per_node_gb=adv_config["storage"]["max_gb_por_nodo"]["valor"],
        
        # RAM
        ram_heap_ratio=adv_config["ram"]["ratio_heap_ram"]["valor"],
        heap_per_gb_data=adv_config["ram"]["heap_gb_por_gb_datos"]["valor"],
        max_heap_gb=adv_config["ram"]["max_heap_gb_por_nodo"]["valor"],
        
        # CPU
        cpu_per_gb_day=adv_config["cpu"]["cores_por_gb_dia"]["valor"],
        min_cpu_cores=adv_config["cpu"]["min_cores_por_nodo"]["valor"],
        
        # Cluster
        min_nodes=adv_config["cluster"]["min_nodos_ha"]["valor"],
        
        # Logstash
        logstash_base_ram_gb=adv_config["logstash"]["ram_base_gb"]["valor"],
        logstash_ram_per_1k_events=adv_config["logstash"]["ram_por_1k_eventos"]["valor"],
        logstash_base_cpu=adv_config["logstash"]["cpu_base"]["valor"],
        logstash_cpu_per_2k_events=adv_config["logstash"]["cpu_por_2k_eventos"]["valor"],
        logstash_max_events_per_instance=adv_config["logstash"]["max_eventos_por_instancia"]["valor"],
        
        # Kibana
        kibana_ram_gb=adv_config["kibana"]["ram_gb_por_instancia"]["valor"],
        kibana_cpu_cores=adv_config["kibana"]["cpu_cores_por_instancia"]["valor"],
        kibana_users_per_instance=adv_config["kibana"]["usuarios_por_instancia"]["valor"],
        
        # Red
        network_overhead_factor=adv_config["red"]["overhead_factor"]["valor"],
        avg_event_size_bytes=adv_config["red"]["tamaño_promedio_evento_bytes"]["valor"]
    )

def ejecutar_calculo(config_data, ejemplo=None):
    """Ejecuta el cálculo basado en la configuración"""
    
    # Determinar qué configuración usar
    if ejemplo and ejemplo in config_data["ejemplos_uso"]:
        params = config_data["ejemplos_uso"][ejemplo]
        print(f"🎯 Ejecutando ejemplo: {ejemplo.upper()}")
        print(f"📝 Descripción: {config_data['ejemplos_uso'][ejemplo]['descripcion']}")
    else:
        params = config_data["parametros_entrada"]
        print("🎯 Ejecutando con parámetros personalizados")
    
    # Crear calculadora con configuración avanzada si existe
    config_avanzada = crear_config_avanzada(config_data)
    calculator = ELKCalculator(config_avanzada)
    
    # Extraer parámetros
    daily_gb = params["datos_diarios_gb"] if "datos_diarios_gb" in params else params["datos_diarios_gb"]["valor"]
    retention_days = params["dias_retencion"] if "dias_retencion" in params else params["dias_retencion"]["valor"]
    data_type_str = params["tipo_datos"] if "tipo_datos" in params else params["tipo_datos"]["valor"]
    concurrent_users = params["usuarios_concurrentes"] if "usuarios_concurrentes" in params else params["usuarios_concurrentes"]["valor"]
    events_per_second = params.get("eventos_por_segundo") if "eventos_por_segundo" in params else params.get("eventos_por_segundo", {}).get("valor")
    num_nodes = params.get("nodos_elasticsearch") if "nodos_elasticsearch" in params else params.get("nodos_elasticsearch", {}).get("valor")
    
    # Convertir tipo de datos
    data_type = obtener_tipo_datos(data_type_str)
    
    # Mostrar parámetros que se van a usar
    print(f"\n📋 PARÁMETROS DE ENTRADA:")
    print(f"  • Datos diarios: {daily_gb} GB")
    print(f"  • Días de retención: {retention_days}")
    print(f"  • Tipo de datos: {data_type_str.upper()}")
    print(f"  • Usuarios concurrentes: {concurrent_users}")
    if events_per_second:
        print(f"  • Eventos/segundo: {events_per_second:,}")
    else:
        print(f"  • Eventos/segundo: Calculado automáticamente")
    if num_nodes:
        print(f"  • Nodos Elasticsearch: {num_nodes}")
    else:
        print(f"  • Nodos Elasticsearch: Calculado automáticamente")
    
    # Ejecutar cálculo
    try:
        results = calculator.calculate_full_stack(
            daily_gb=daily_gb,
            retention_days=retention_days,
            events_per_second=events_per_second,
            concurrent_users=concurrent_users,
            data_type=data_type,
            num_nodes=num_nodes
        )
        
        # Mostrar resultados
        calculator.print_results(results)
        
        # Exportar resultados
        nombre_archivo = f"resultados_{ejemplo or 'personalizado'}.json"
        export_result = calculator.export_to_json(results, nombre_archivo)
        print(f"\n💾 {export_result}")
        
        return results
        
    except Exception as e:
        print(f"❌ Error durante el cálculo: {e}")
        return None

def mostrar_menu_ejemplos(config_data):
    """Muestra un menú de ejemplos disponibles"""
    print("\n🎯 EJEMPLOS DISPONIBLES:")
    for nombre, ejemplo in config_data["ejemplos_uso"].items():
        print(f"  • {nombre}: {ejemplo['descripcion']}")

def main():
    """Función principal"""
    print("🚀 CALCULADORA ELK - EJECUTOR CON CONFIGURACIÓN")
    print("=" * 60)
    
    # Cargar configuración
    config_data = cargar_configuracion()
    
    # Verificar argumentos de línea de comandos
    if len(sys.argv) > 1:
        ejemplo = sys.argv[1]
        if ejemplo in config_data["ejemplos_uso"]:
            ejecutar_calculo(config_data, ejemplo)
        else:
            print(f"❌ Ejemplo '{ejemplo}' no encontrado")
            mostrar_menu_ejemplos(config_data)
    else:
        # Mostrar opciones
        print("\n¿Qué deseas hacer?")
        print("1. Usar parámetros personalizados del archivo de configuración")
        print("2. Ejecutar un ejemplo predefinido")
        print("3. Ver ejemplos disponibles")
        
        try:
            opcion = input("\nSelecciona una opción (1-3): ").strip()
            
            if opcion == "1":
                ejecutar_calculo(config_data)
            elif opcion == "2":
                mostrar_menu_ejemplos(config_data)
                ejemplo = input("\nIngresa el nombre del ejemplo: ").strip()
                if ejemplo in config_data["ejemplos_uso"]:
                    ejecutar_calculo(config_data, ejemplo)
                else:
                    print(f"❌ Ejemplo '{ejemplo}' no encontrado")
            elif opcion == "3":
                mostrar_menu_ejemplos(config_data)
            else:
                print("❌ Opción no válida")
                
        except KeyboardInterrupt:
            print("\n\n👋 Saliendo...")
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
