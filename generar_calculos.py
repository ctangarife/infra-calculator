#!/usr/bin/env python3
"""
Script para generar cálculos ELK y crear tabla de componentes
"""

from main import ELKCalculator, ELKConfig, DataType

def generar_calculos_elk():
    """Genera cálculos para diferentes escenarios"""
    
    print("CALCULADORA ELK - GENERANDO CALCULOS")
    print("=" * 60)
    
    calculator = ELKCalculator()
    
    # Escenario principal: 100GB/día, 30 días (caso del Requirements.txt)
    print("\nESCENARIO PRINCIPAL: 100GB/día, 30 días retención")
    results_principal = calculator.calculate_full_stack(
        daily_gb=100,
        retention_days=30,
        concurrent_users=20,
        data_type=DataType.LOGS
    )
    
    # Escenario con alta disponibilidad: 3 nodos mínimo
    print("\nESCENARIO HA: 100GB/día, 30 días, 3 nodos mínimo")
    results_ha = calculator.calculate_full_stack(
        daily_gb=100,
        retention_days=30,
        concurrent_users=20,
        data_type=DataType.LOGS,
        num_nodes=3
    )
    
    # Escenario grande: 500GB/día (para casos enterprise)
    print("\nESCENARIO ENTERPRISE: 500GB/día, 90 días retención")
    results_enterprise = calculator.calculate_full_stack(
        daily_gb=500,
        retention_days=90,
        concurrent_users=50,
        data_type=DataType.LOGS
    )
    
    return {
        'principal': results_principal,
        'ha': results_ha,
        'enterprise': results_enterprise
    }

def crear_tabla_componentes(calculos):
    """Crea la tabla de componentes basada en los cálculos"""
    
    print("\n" + "=" * 80)
    print("TABLA DE COMPONENTES ELK - ESPECIFICACIONES ACTUALIZADAS")
    print("=" * 80)
    
    # Usar el escenario HA para las especificaciones
    calc = calculos['ha']
    es = calc['elasticsearch']
    ls = calc['logstash']
    kb = calc['kibana']
    
    tabla = f"""
| Componente | Subcomponente | S.O. | CPU | RAM | Almacenamiento | Puertos | Función Principal | Ubicación |

## CAPA DE FUENTES DE DATOS

| PostgreSQL Server | Filebeat Agent | Ubuntu 22.04 LTS | 4 cores | 8 GB | 500 GB SSD | 5432, 5044 | Base de datos principal y envío de logs | Capa de Fuentes |
| Apache/Nginx Server | Filebeat Agent | Ubuntu 22.04 LTS | 4 cores | 8 GB | 500 GB SSD | 80, 443, 5044 | Servidor web y envío de logs de acceso/error | DMZ |
| Docker Host | Filebeat Agent | Ubuntu 22.04 LTS | 4 cores | 8 GB | 500 GB SSD | 2376, 5044 | Contenedores y envío de logs de aplicaciones | Capa de Fuentes |
| pfSense Firewall | Syslog Client | FreeBSD (pfSense) | 2 cores | 4 GB | 100 GB SSD | 514, 6514 | Firewall perimetral y envío de logs de seguridad | DMZ/Perímetro |

## CAPA DE PROCESAMIENTO

| Logstash Server 1 | Procesador Principal | Ubuntu 22.04 LTS | {ls['cpu_cores_per_instance']} cores | {ls['ram_gb_per_instance']} GB | 300 GB SSD | 5044, 514, 9200 | Procesamiento, filtrado y normalización de logs | Capa de Procesamiento |
| Logstash Server 2 | Procesador Secundario | Ubuntu 22.04 LTS | {ls['cpu_cores_per_instance']} cores | {ls['ram_gb_per_instance']} GB | 300 GB SSD | 5044, 514, 9200 | Procesamiento, filtrado y normalización de logs | Capa de Procesamiento |
| HAProxy Logstash | Load Balancer | Ubuntu 22.04 LTS | 2 cores | 2 GB | 100 GB SSD | 5044, 8080 | Balanceador de carga para Logstash | Capa de Procesamiento |

## CAPA DE ALMACENAMIENTO

| Elasticsearch Nodo 1 | Master Node | Ubuntu 22.04 LTS | {es['cpu_cores_per_node']} cores | {es['ram_gb_per_node']} GB | {es['storage_gb_per_node']} GB SSD | 9200, 9300 | Almacenamiento, indexación y búsqueda (nodo maestro) | Capa de Almacenamiento |
| Elasticsearch Nodo 2 | Data Node | Ubuntu 22.04 LTS | {es['cpu_cores_per_node']} cores | {es['ram_gb_per_node']} GB | {es['storage_gb_per_node']} GB SSD | 9200, 9300 | Almacenamiento, indexación y búsqueda (nodo de datos) | Capa de Almacenamiento |
| Elasticsearch Nodo 3 | Data Node | Ubuntu 22.04 LTS | {es['cpu_cores_per_node']} cores | {es['ram_gb_per_node']} GB | {es['storage_gb_per_node']} GB SSD | 9200, 9300 | Almacenamiento, indexación y búsqueda (nodo de datos) | Capa de Almacenamiento |
| HAProxy Elasticsearch | Load Balancer | Ubuntu 22.04 LTS | 4 cores | 4 GB | 200 GB SSD | 9200, 8080 | Balanceador de carga para Elasticsearch | Capa de Almacenamiento |

## CAPA DE VISUALIZACIÓN

| Kibana Server 1 | Dashboard Engine | Ubuntu 22.04 LTS | {kb['cpu_cores_per_instance']} cores | {kb['ram_gb_per_instance']} GB | 200 GB SSD | 5601, 9200 | Visualización y análisis de logs | Capa de Visualización |
| Kibana Server 2 | Dashboard Engine | Ubuntu 22.04 LTS | {kb['cpu_cores_per_instance']} cores | {kb['ram_gb_per_instance']} GB | 200 GB SSD | 5601, 9200 | Visualización y análisis de logs | Capa de Visualización |
| HAProxy Kibana | Load Balancer | Ubuntu 22.04 LTS | 2 cores | 2 GB | 100 GB SSD | 5601, 8080 | Balanceador de carga para Kibana | Capa de Visualización |

## INFRAESTRUCTURA DE SOPORTE

| NAS/Backup Server | Storage Repository | Ubuntu 22.04 LTS | 4 cores | 8 GB | 10 TB HDD | 2049, 22 | Backup de índices y snapshots | Capa de Backup |
| Monitoring Server | Prometheus/Grafana | Ubuntu 22.04 LTS | 4 cores | 8 GB | 1 TB SSD | 9090, 3000, 9100 | Monitoreo de infraestructura y alertas | Capa de Gestión |
| Configuration Server | Ansible/Terraform | Ubuntu 22.04 LTS | 2 cores | 4 GB | 200 GB SSD | 22, 8080 | Gestión de configuración y automatización | Capa de Gestión |
| Redis Cache | Session Store | Ubuntu 22.04 LTS | 2 cores | 4 GB | 100 GB SSD | 6379 | Cache de sesiones y consultas | Capa de Almacenamiento |

## RESUMEN DE RECURSOS TOTALES

| **TOTALES DEL CLUSTER** | | | | | | | | |
| **RAM Total** | | | | **{calc['totals']['total_ram_gb']} GB** | | | | |
| **CPU Total** | | | | **{calc['totals']['total_cpu_cores']} cores** | | | | |
| **Storage Total** | | | | **{calc['totals']['total_storage_gb']:,} GB** | | | | |
| **Instancias Total** | | | | **{calc['totals'].get('total_instances', 'N/A')}** | | | | |
| **Costo Estimado** | | | | **${calc['cost_estimates']['total_estimated_cost_usd_month']:,.2f}/mes** | | | | |
"""
    
    return tabla

def mostrar_detalles_calculos(calculos):
    """Muestra detalles de los cálculos generados"""
    
    print("\n" + "=" * 80)
    print("DETALLES DE CALCULOS GENERADOS")
    print("=" * 80)
    
    for nombre, calc in calculos.items():
        print(f"\n--- ESCENARIO: {nombre.upper()} ---")
        print(f"Datos diarios: {calc['input_parameters']['daily_gb']} GB")
        print(f"Días retención: {calc['input_parameters']['retention_days']}")
        print(f"Eventos/segundo: {calc['input_parameters']['events_per_second']:,.0f}")
        
        es = calc['elasticsearch']
        ls = calc['logstash']
        kb = calc['kibana']
        totals = calc['totals']
        costs = calc['cost_estimates']
        
        print(f"\nElasticsearch:")
        print(f"  Nodos: {es['nodes']}")
        print(f"  CPU por nodo: {es['cpu_cores_per_node']} cores")
        print(f"  RAM por nodo: {es['ram_gb_per_node']} GB")
        print(f"  Storage por nodo: {es['storage_gb_per_node']:,} GB")
        
        print(f"\nLogstash:")
        print(f"  Instancias: {ls['instances']}")
        print(f"  CPU por instancia: {ls['cpu_cores_per_instance']} cores")
        print(f"  RAM por instancia: {ls['ram_gb_per_instance']} GB")
        
        print(f"\nKibana:")
        print(f"  Instancias: {kb['instances']}")
        print(f"  CPU por instancia: {kb['cpu_cores_per_instance']} cores")
        print(f"  RAM por instancia: {kb['ram_gb_per_instance']} GB")
        
        print(f"\nTotales:")
        print(f"  RAM total: {totals['total_ram_gb']} GB")
        print(f"  CPU total: {totals['total_cpu_cores']} cores")
        print(f"  Storage total: {totals['total_storage_gb']:,} GB")
        print(f"  Costo mensual: ${costs['total_estimated_cost_usd_month']:,.2f}")

def main():
    """Función principal"""
    
    # Generar cálculos
    calculos = generar_calculos_elk()
    
    # Mostrar detalles
    mostrar_detalles_calculos(calculos)
    
    # Crear tabla
    tabla = crear_tabla_componentes(calculos)
    print(tabla)
    
    # Guardar tabla en archivo
    with open('tabla_componentes_elk.md', 'w', encoding='utf-8') as f:
        f.write("# TABLA DE COMPONENTES ELK - ESPECIFICACIONES ACTUALIZADAS\n")
        f.write(f"*Generado automáticamente usando calculadora ELK*\n")
        f.write(f"*Fecha: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n")
        f.write(tabla)
    
    print(f"\n" + "=" * 80)
    print("TABLA GUARDADA EN: tabla_componentes_elk.md")
    print("=" * 80)

if __name__ == "__main__":
    main()
