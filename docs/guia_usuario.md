# Guía de usuario

AthletaGuard muestra, para cada jugadora, la evolución de su carga de entrenamiento y su bienestar, y estima el **riesgo de fatiga percibida alta para el día siguiente** (bajo, moderado o alto).

> **Aviso:** es un indicador orientativo. **No es un diagnóstico médico**, no predice lesiones y no sustituye el criterio del cuerpo técnico o sanitario.

## 1. Abrir la aplicación

1. En Windows, desde la carpeta del proyecto, ejecuta `.\start.ps1`. La primera vez prepara el entorno, los datos y el modelo (unos minutos). Las siguientes, arranca en segundos.
2. Abre <http://localhost:8000> en el navegador.
3. Para cerrar la aplicación, pulsa `Ctrl+C` en la consola.

En el pie de página aparece "Servicio activo. Modelo v1.0 cargado.". Si dice "Servicio degradado", falta la base de datos o el modelo: vuelve a ejecutar `.\start.ps1`.

## 2. Elegir jugadora y periodo

- **Deportista:** elige una jugadora (por ejemplo, `TeamA-02 (TeamA)`). Debajo se indica el periodo en el que tiene datos.
- **Desde / Hasta:** limita los gráficos y las tablas a un periodo y pulsa **Aplicar filtro**. Los calendarios solo dejan elegir días dentro del periodo con datos.

## 3. Calcular el riesgo

1. Deja **Datos hasta el día** vacío para usar el último día válido, o elige un día concreto.
2. Pulsa **Calcular riesgo**. Mientras calcula, el botón muestra "Calculando...".
3. El resultado muestra el nivel con **color, símbolo y texto** (● bajo, ▲ moderado, ■ alto), la probabilidad, el día previsto y la versión del modelo.

Calcular dos veces el mismo día no duplica la predicción: se actualiza la fila del histórico.

### Cómo interpretar el nivel

En el periodo de test, la proporción de días con fatiga alta real fue:

| Nivel | Fatiga alta real |
|---|---|
| ● Bajo | 6,4 % |
| ▲ Moderado | 16,0 % |
| ■ Alto | 38,3 % |

Un riesgo alto **no** significa que la jugadora vaya a estar fatigada: aproximadamente 6 de cada 10 alertas altas son falsas. Úsalo para decidir a quién conviene preguntar o vigilar, no para tomar decisiones automáticas.

## 4. Gráficos y tablas

- **Carga acumulada en 7 días** y **carga por semana:** volumen de entrenamiento (sRPE = esfuerzo percibido × minutos).
- **ACWR:** carga de la última semana frente a la de las últimas 4 semanas. La zona sombreada (0,8 a 1,3) es el rango habitual.
- **Bienestar:** medias de 7 días de fatiga, dolor muscular y calidad de sueño (escala de 1 a 5).
- **Modelo en servicio:** versión, fecha de entrenamiento, umbrales de riesgo, AUC-PR de test y predicciones registradas.
- **Histórico de predicciones** y **últimas sesiones** (las 20 más recientes).

Debajo de cada gráfico se escribe su último valor, para no depender solo de lo visual.

## 5. Mensajes de error

| Mensaje | Qué hacer |
|---|---|
| "La fecha … no tiene 28 días de historial" | Elige un día posterior: el modelo necesita 4 semanas de datos previos |
| "La fecha … está en una racha sin seguimiento" | Esa jugadora no registró carga durante 14 días o más: elige otro día |
| "No se puede conectar con el servidor" | La aplicación está cerrada: ejecuta `.\start.ps1` |
| "No hay modelo cargado" | Ejecuta `.\start.ps1 --reconstruir` |
