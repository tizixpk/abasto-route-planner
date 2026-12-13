# Compará viajes individuales y compartidos

Abasto elige la combinación de recorridos de menor costo entre los que vos proponés. Cada productor entrega toda su carga en un solo viaje. Para practicar podés usar el ejemplo ficticio sin instalar nada.

## Probá el ejemplo en el navegador

1. [Descargá el HTML](https://github.com/tizixpk/abasto-route-planner/releases/latest/download/abasto.html) y abrilo en tu navegador. Si tenés una copia del proyecto, también podés abrir [index.html](index.html) desde la carpeta `docs`.
2. Elegí **ES**. Empezá con los cuatro productores de 500 kg y el vehículo de 1.200 kg.
3. Cambiá un dato por vez. Usá **Restablecer** antes de probar la fila siguiente.
4. Elegí **Descargar JSON** para conservar los datos de entrada. El navegador los guarda en tu dispositivo.

| Cambio sobre el ejemplo inicial | Recorridos esperados | Costo total en UC |
|---|---|---:|
| Ninguno | AB y CD | 990 |
| Capacidad de 900 kg | A, B, C y D | 1.680 |
| Deshabilitar CD | AB, C y D | 1.350 |
| Extra de 330 por viaje compartido | AB y CD | 1.650 |
| Extra de 330,01 por viaje compartido | A, B y CD | 1.650,01 |
| Capacidad de 499 kg | Ninguna carga entra en el vehículo | Sin solución |

UC es una unidad monetaria ficticia. Para verificar el primer resultado, sumá los dos cargos fijos de 100 y los 79 km a 10 por km. Los cuatro viajes individuales cuestan 1.680. La diferencia es 690, equivalente al 41,07 % en este ejemplo.

El punto de empate explica el cambio de recorridos. Llevar A y B por separado cuesta 800. Juntos cuestan 470 antes del extra. Con un extra de 330 ambas opciones cuestan 800 y gana AB porque recorre 23 km menos. Un centésimo más alcanza para que convenga separarlos.

## Usá datos de una planilla

Descomprimí [el proyecto completo](https://github.com/tizixpk/abasto-route-planner/archive/refs/heads/main.zip). Copiá [la carpeta de ejemplo](../examples/csv) con el nombre `mi-caso` en la raíz del proyecto. Cada tabla se guarda por separado como CSV en UTF-8. Usá **coma para separar las columnas y punto para los decimales**. Por ejemplo, escribí `330.01`. Si tu planilla usa punto y coma como separador, cambialo al exportar.

- En [settings.csv](../examples/csv/settings.csv) completá una sola fila con la capacidad en kg, el costo por km y el costo fijo por viaje.
- En [producers.csv](../examples/csv/producers.csv) cargá de 1 a 20 identificadores únicos y los kilos de cada productor. Usá códigos anónimos sin el símbolo `|`.
- En [routes.csv](../examples/csv/routes.csv) escribí una fila por recorrido. Para compartir un viaje, uní los códigos con `|`. Informá los kilómetros de ida y vuelta, la habilitación del recorrido y el costo extra opcional. El costo extra se cobra una vez por viaje.

Por ejemplo, este recorrido incluye a los productores A y B, tiene 37 km en total y suma 15,50 UC al costo del viaje.

```csv
id,producers,km,eligible,extra_cost
AB,A|B,37,true,15.50
```

Conservá también las filas de los recorridos individuales para que el programa pueda comparar las dos alternativas. Marcá `true` solo cuando hayas verificado caminos, destinos, horarios y condiciones de transporte. Usá `false` para excluir un candidato.

## Ejecutá el cálculo con Python

Desde la raíz del proyecto, con Python 3.10 o superior, ejecutá la línea correspondiente. En Windows también podés usar `py` en lugar de `python`.

```sh
python -m abasto_routes mi-caso
python -m abasto_routes mi-caso --optimize-only
python -m abasto_routes examples/csv --sensitivity examples/sensitivity.json
```

Para reproducir el escenario del navegador, copiá el JSON descargado a la raíz del proyecto y ejecutá `python -m abasto_routes abasto.json`. Compará `optimized.routes`, `optimized.cost` y `optimized.km` con la pantalla. La consola muestra hasta cuatro decimales en el porcentaje y la pantalla muestra dos.

## Interpretá un error

| Mensaje | Qué revisar |
|---|---|
| `routes.csv:4` | La línea 4 del archivo, contando el encabezado. |
| `Duplicate JSON key` | Hay dos campos con la misma clave. Revisá ambos valores antes de corregirlos. |
| `No feasible individual baseline` | Falta un viaje individual para algún productor. Probá `--optimize-only` si solo querés el plan coordinado. |
| `no eligible route within capacity` | Revisá los kilos y los recorridos habilitados para los códigos indicados. |
| `candidate routes overlap` | Los recorridos disponibles obligarían a repetir al menos un productor. Por ejemplo, AB y BC cubren a los tres productores pero repiten a B. |

## Compartí una verificación independiente

Si probaste el modelo en una clase o con una planilla propia, podés [informar el resultado](https://github.com/tizixpk/abasto-route-planner/issues/new/choose). Incluí la versión, un caso mínimo con códigos ficticios, tu cálculo por otro método y el resultado obtenido. Distinguí siempre una simulación de una medición real. Omití nombres, domicilios, coordenadas y datos comerciales sensibles.

[Volver a la documentación](../README.md)
