# 🔧 Configuración de la Calculadora ELK

Este directorio contiene archivos para facilitar la configuración y ejecución de la Calculadora ELK.

## 📁 Archivos Incluidos

### 1. `config_ejemplo.json`
Archivo de configuración JSON autoexplicativo con:
- **Parámetros de entrada**: Valores principales para los cálculos
- **Configuración avanzada**: Parámetros técnicos personalizables
- **Estimaciones de costos**: Precios por proveedor de cloud
- **Ejemplos predefinidos**: Configuraciones para diferentes escenarios

### 2. `main.py`
Script Python que carga la configuración y ejecuta los cálculos automáticamente.

### 3. `main.py`
La calculadora ELK refactorizada con todas las mejoras.

## 🚀 Uso Rápido

### Opción 1: Usar el script interactivo
```bash
python main.py
```

### Opción 2: Ejecutar un ejemplo específico
```bash
python main.py pequeno
python main.py mediano
python main.py grande
python main.py metricas
python main.py apm
```

### Opción 3: Modificar configuración y ejecutar
1. Edita `config_ejemplo.json`
2. Modifica los valores en `parametros_entrada`
3. Ejecuta: `python main.py`

## ⚙️ Configuración de Parámetros

### Parámetros Principales (`parametros_entrada`)

| Parámetro | Descripción | Ejemplo |
|-----------|-------------|---------|
| `datos_diarios_gb` | Volumen de datos por día en GB | `100` |
| `dias_retencion` | Días de retención de datos | `30` |
| `tipo_datos` | Tipo de datos: `logs`, `metrics`, `apm`, `uptime` | `"logs"` |
| `usuarios_concurrentes` | Usuarios simultáneos en Kibana | `20` |
| `eventos_por_segundo` | Eventos/segundo (opcional) | `null` (calculado automáticamente) |
| `nodos_elasticsearch` | Número de nodos (opcional) | `null` (calculado automáticamente) |

### Tipos de Datos Soportados

| Tipo | Descripción | Características |
|------|-------------|-----------------|
| `logs` | Logs de aplicaciones/sistemas | Alto volumen, alta compresión |
| `metrics` | Métricas de sistemas | Bajo volumen, alta frecuencia |
| `apm` | Application Performance Monitoring | Volumen medio |
| `uptime` | Monitoreo de disponibilidad | Muy bajo volumen |

## 📊 Ejemplos Predefinidos

### 🔹 Pequeño
- **Uso**: Desarrollo o pruebas
- **Datos**: 10 GB/día, 7 días retención
- **Usuarios**: 5 concurrentes

### 🔹 Mediano  
- **Uso**: Producción típica
- **Datos**: 100 GB/día, 30 días retención
- **Usuarios**: 20 concurrentes

### 🔹 Grande
- **Uso**: Empresa o alto volumen
- **Datos**: 500 GB/día, 90 días retención
- **Usuarios**: 50 concurrentes

### 🔹 Métricas
- **Uso**: Monitoreo de métricas
- **Datos**: 50 GB/día, 365 días retención
- **Usuarios**: 15 concurrentes

### 🔹 APM
- **Uso**: Monitoreo de aplicaciones
- **Datos**: 25 GB/día, 14 días retención
- **Usuarios**: 10 concurrentes

## 🔧 Configuración Avanzada

Si necesitas personalizar los cálculos, puedes modificar los valores en `configuracion_avanzada`:

### Storage
- `overhead_replicas_indices`: Factor de overhead para réplicas (1.2 = 20% extra)
- `margen_seguridad`: Margen de seguridad adicional (1.2 = 20% extra)
- `max_gb_por_nodo`: Máximo GB por nodo Elasticsearch

### RAM
- `ratio_heap_ram`: Relación RAM total = heap × ratio
- `heap_gb_por_gb_datos`: GB de heap por cada GB de datos
- `max_heap_gb_por_nodo`: Máximo heap por nodo (límite técnico: 31GB)

### CPU
- `cores_por_gb_dia`: Cores por cada GB de datos diarios
- `min_cores_por_nodo`: Mínimo cores por nodo

### Logstash
- `ram_base_gb`: RAM base para Logstash
- `ram_por_1k_eventos`: GB adicionales por cada 1000 eventos/segundo
- `cpu_base`: Cores base para Logstash
- `cpu_por_2k_eventos`: Cores adicionales por cada 2000 eventos/segundo

### Kibana
- `ram_gb_por_instancia`: RAM por instancia de Kibana
- `cpu_cores_por_instancia`: Cores por instancia de Kibana
- `usuarios_por_instancia`: Máximo usuarios por instancia

## 💰 Estimaciones de Costos

El archivo incluye precios aproximados mensuales para diferentes proveedores:

| Recurso | AWS | Azure | GCP |
|---------|-----|-------|-----|
| RAM (por GB) | $12-20 | $10-18 | $8-16 |
| CPU (por core) | $20-35 | $18-30 | $15-28 |
| Storage (por GB) | $0.08-0.15 | $0.06-0.12 | $0.05-0.10 |

## 📤 Salida

El script genera:
1. **Resultados en consola**: Información detallada y formateada
2. **Archivo JSON**: `resultados_[ejemplo].json` con todos los datos
3. **Estimaciones de costos**: Desglose mensual por recurso

## 🛠️ Personalización

### Crear tu propia configuración:
1. Copia `config_ejemplo.json` a `mi_config.json`
2. Modifica los valores según tus necesidades
3. Ejecuta: `python main.py` (cambia el nombre del archivo en el script)

### Agregar nuevos ejemplos:
1. Edita `config_ejemplo.json`
2. Añade tu ejemplo en la sección `ejemplos_uso`
3. Ejecuta: `python main.py nombre_ejemplo`

## ❓ Preguntas Frecuentes

**Q: ¿Puedo usar valores decimales?**
A: Sí, todos los valores numéricos aceptan decimales.

**Q: ¿Qué pasa si no especifico eventos/segundo?**
A: Se calcula automáticamente basado en GB/día y tipo de datos.

**Q: ¿Cómo sé cuántos nodos necesito?**
A: Si no especificas nodos, se calcula automáticamente basado en storage total y límites por nodo.

**Q: ¿Los precios son exactos?**
A: Son estimaciones. Ajusta los valores en `estimaciones_costo` según tu proveedor.

**Q: ¿Puedo modificar los multiplicadores por tipo de datos?**
A: Actualmente están hardcodeados, pero puedes ajustar otros parámetros para compensar.
