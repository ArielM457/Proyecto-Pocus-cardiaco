# POCUS Frontend - Sistema de Análisis Ecocardiográfico

Frontend Angular 19+ para la plataforma médica de análisis ecocardiográfico POCUS.

## Requisitos

- Node.js 18+
- npm 9+
- Angular CLI 19+

## Instalación

```bash
# Instalar dependencias
npm install

# Iniciar servidor de desarrollo
npm start
```

El servidor estará disponible en `http://localhost:4200`

## Configuración

El archivo de configuración está en `src/app/core/config/environment.ts`:

```typescript
export const environment = {
  production: false,
  apiUrl: 'http://localhost:8000/api/v1'
};
```

## Estructura del Proyecto

```
src/app/
├── core/
│   ├── config/
│   │   └── environment.ts      # Configuración (URL del API)
│   └── services/
│       ├── api.service.ts      # Servicio base HTTP
│       ├── upload.service.ts  # Upload de imágenes
│       ├── process.service.ts # Procesamiento de imágenes
│       └── prediction.service.ts # Predicción y reportes
│
├── shared/
│   ├── models/
│   │   ├── measurement.model.ts
│   │   └── prediction.model.ts
│   └── ui/
│       ├── layout/           # Layout principal
│       ├── card/             # Componente Card
│       ├── button/           # Componente Button
│       ├── loader/           # Loader global
│       └── modal/            # Modal
│
└── features/
    ├── dashboard/            # Panel principal
    ├── upload/               # Subir imagen
    ├── results/              # Resultados
    └── report-view/          # Ver reporte
```

## Flujo de la Aplicación

1. **Dashboard**: Pantalla de inicio con resumen del último análisis
2. **Upload**: Subir imagen POCUS y configurar parámetros
3. **Process**: Procesar imagen y obtener métricas (EPSS/TAPSE)
4. **Predict**: Obtener probabilidad de DVI
5. **Report**: Generar y visualizar reporte clínico

## Scripts Disponibles

| Comando | Descripción |
|---------|-------------|
| `npm start` | Iniciar servidor de desarrollo |
| `npm run build` | Construir para producción |
| `npm run watch` | Construir en modo watch |

## Conexión con Backend

El frontend se conecta al backend en `http://localhost:8000`. Asegúrate de que el backend esté ejecutándose.

### Endpoints utilizados:

- `POST /api/v1/upload-image` - Subir imagen
- `POST /api/v1/process-image` - Procesar imagen
- `POST /api/v1/predict` - Predicción DVI
- `POST /api/v1/generate-report` - Generar reporte

## Diseño

El sistema usa una paleta de colores hospitalaria:

- Verdes claros para fondos (`#DAF1DE`, `#8EB69B`)
- Verdes oscuros para elementos destacados (`#051F20`, `#163832`)
- Open Sans como tipografía

## Construido con

- Angular 19+
- Standalone Components
- Signals para estado reactivo
- Nueva sintaxis de control flow (@if, @for, @switch)
- SCSS con design tokens
- HttpClient + RxJS
