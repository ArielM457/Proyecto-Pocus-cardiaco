# Guía de Configuración Postman - POCUS Backend

## 📋 Resumen

Este documento describe cómo importar y usar la colección de Postman para probar los endpoints del sistema POCUS Backend.

## 🚀 Instrucciones de Importación

### Paso 1: Importar Colección
1. Abrir Postman
2. Click en **Import** (esquina superior izquierda)
3. Arrastrar el archivo `POCUS_Backend_Postman_Collection.json` o seleccionarlo
4. La colección aparecerá en el panel izquierdo

### Paso 2: Configurar Variables
1. En la colección, ir a la pestaña **Variables**
2. Configurar:
   - `baseUrl`: `http://localhost:8000` (o tu URL de producción)
   - `patientId`: Se llenará automáticamente tras crear un paciente
   - `measurementId`: Se llenará tras procesar una imagen

---

## 🔄 Flujo de Pruebas Recomendado

### 1. Verificar Servidor
```
GET {{baseUrl}}/health
```
**Esperado:** `{"status": "healthy", "service": "pocus-backend", "version": "1.0.0"}`

---

### 2. Crear Paciente
```
POST {{baseUrl}}/api/v1/patients
```
**Body (JSON):**
```json
{
    "nombre": "Juan Pérez García",
    "edad": 67,
    "sexo": "Masculino"
}
```
**Acción:** Copiar el `patient_id` de la respuesta y guardarlo en la variable `patientId` de Postman.

---

### 3. Subir Imagen (Opcional - Simulado)
```
POST {{baseUrl}}/api/v1/upload-image
```
**Body (Form-Data):**
- `file`: [Seleccionar archivo JPEG]
- `patient_id`: {{patientId}}

> ⚠️ **Nota:** Este endpoint requiere Azure Blob Storage configurado. Para pruebas locales sin Azure, ver "Pruebas sin Azure".

---

### 4. Procesar Imagen
```
POST {{baseUrl}}/api/v1/process-image
```
**Body (JSON):**
```json
{
    "image_url": "https://ejemplo.com/imagen-pocus.jpg",
    "scale_mm": 10.0,
    "patient_id": "{{patientId}}"
}
```
**Esperado:**
```json
{
    "success": true,
    "measurements": {
        "epss_mm": 12.4,
        "tapse_mm": 15.2,
        "vd_vi_ratio": 0.9,
        "vi_diameter_mm": 52.1
    },
    "image_url": "https://..."
}
```

---

### 5. Ejecutar Predicción
```
POST {{baseUrl}}/api/v1/predict
```
**Body (JSON):**
```json
{
    "patient_id": "{{patientId}}",
    "epss_mm": 12.4,
    "tapse_mm": 15.2,
    "vd_vi_ratio": 0.9,
    "vi_diameter_mm": 52.1
}
```
**Esperado:**
```json
{
    "success": true,
    "prediction": {
        "probability_dvi": 0.72,
        "threshold": 0.5,
        "classification": "high_risk"
    }
}
```

---

### 6. Generar Reporte Clínico
```
POST {{baseUrl}}/api/v1/generate-report
```
**Body (JSON):**
```json
{
    "patient_id": "{{patientId}}",
    "template": "TEMPLATE_A"
}
```
**Esperado:**
```json
{
    "success": true,
    "report": {
        "datos_generales": "...",
        "mediciones_derivadas": "...",
        "interpretacion": "...",
        "probabilidad_dvi": "...",
        "estratificacion_riesgo": "...",
        "recomendaciones": "...",
        "nota_limitacion": "..."
    },
    "generated_at": "2024-01-15T10:30:00Z"
}
```

---

## 🧪 Pruebas Sin Azure Blob

Para probar el sistema sin tener Azure configurado, puedes:

### Opción 1: Usar el endpoint de reporte simple
```
POST {{baseUrl}}/api/v1/generate-report/simple
```
No requiere base de datos ni Azure.

### Opción 2: Simular respuestas
El modelo de inferencia tiene un **modo placeholder** que funciona sin el archivo `model.pkl`.

---

## 📊 Códigos de Respuesta Esperados

| Código | Significado |
|--------|-------------|
| 200 | Éxito |
| 400 | Solicitud inválida (datos malformados) |
| 404 | Recurso no encontrado |
| 500 | Error interno del servidor |

---

## 🎯 Casos de Prueba

### Caso 1: Paciente Normal
```json
{
    "epss_mm": 8.0,
    "tapse_mm": 22.0,
    "vd_vi_ratio": 0.5
}
```
**Esperado:** `classification: "low_risk"`

### Caso 2: Paciente con Disfunción
```json
{
    "epss_mm": 20.0,
    "tapse_mm": 12.0,
    "vd_vi_ratio": 1.1
}
```
**Esperado:** `classification: "high_risk"`

### Caso 3: Valores Borderline
```json
{
    "epss_mm": 12.0,
    "tapse_mm": 18.0,
    "vd_vi_ratio": 0.7
}
```
**Depende del modelo:** Puede ser `high_risk` o `low_risk`

---

## 🔧 Configuración de Entorno

### Desarrollo Local
```
baseUrl: http://localhost:8000
```

### Producción
```
baseUrl: https://tu-dominio.com
```

---

## 📝 Notas Importantes

1. **Orden de pruebas:** Se recomienda seguir el orden indicado para que las variables se configuren automáticamente.

2. **Azure OpenAI:** El endpoint `/generate-report` requiere Azure OpenAI configurado en el archivo `.env`.

3. **Validación:** Todos los inputs son validados con Pydantic. Si envías datos inválidos, recibirás un error 400 con detalles.

4. **Logging:** Los logs del servidor muestran información sobre cada request. Útil para debugging.

---

## ❓ Solución de Problemas

### Error 500 al subir imagen
- Verificar que `AZURE_STORAGE_CONNECTION_STRING` esté configurado en `.env`
- Verificar que el contenedor exista en Azure Blob

### Error al generar reporte
- Verificar credenciales de Azure OpenAI en `.env`
- Verificar que el `patient_id` tenga mediciones asociadas

### "Model not found" warning
- Es normal en desarrollo. El sistema usará lógica placeholder.
- Para producción, ejecutar: `python -m app.ml.create_models`

---

## 📞 Endpoints Disponibles

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/` | Info de API |
| POST | `/api/v1/patients` | Crear paciente |
| GET | `/api/v1/patients/:id` | Obtener paciente |
| GET | `/api/v1/patients/:id/measurements` | Listar mediciones |
| POST | `/api/v1/upload-image` | Subir imagen |
| POST | `/api/v1/process-image` | Procesar imagen |
| POST | `/api/v1/predict` | Predicción DVI |
| POST | `/api/v1/generate-report` | Generar reporte |
| POST | `/api/v1/generate-report/simple` | Reporte sin BD |
