"""Herramienta que consulta las políticas internas (la escribe el equipo)."""

from typing import Annotated

from pydantic import Field

from src.reposicion.config import get_settings
from src.reposicion.contratos import (
    ErrorHerramienta,
    RespuestaPoliticas,
    ResultadoConsulta,
)
from src.reposicion.herramientas import herramienta_tipada
from src.reposicion.rag import consultar_politicas, contar_fragmentos
from src.reposicion.servicios import obtener_coleccion

Consulta = Annotated[
    str,
    Field(
        min_length=3,
        max_length=200,
        description="Texto de la consulta.",
    ),
]


@herramienta_tipada  # Ya viene decorada: no la quiten.
def buscar_politicas(
    consultas: Annotated[list[Consulta], Field(min_length=1, max_length=5)],
) -> RespuestaPoliticas | ErrorHerramienta:
    """Busca reglas en las políticas internas de reposición de Mar y Huerta.

    Úsala cuando necesites saber la cobertura mínima, cuándo una reposición es
    urgente, cuánto pedir, cadena de frío, sustitución o compras. Recibe una
    lista de entre 1 y 5 consultas breves en una sola llamada para evitar
    múltiples turnos, por ejemplo
    `["cobertura mínima de la merluza", "cuánto pedir de merluza"]`. Devuelve
    para cada consulta los fragmentos relevantes con su archivo y sección; si
    alguna consulta no encuentra políticas relevantes, su lista viene vacía y
    no debes inventar una regla. Es de solo lectura.
    """
    coleccion = obtener_coleccion()
    if contar_fragmentos(coleccion) == 0:
        return ErrorHerramienta(
            tipo="sin_resultados",
            mensaje="La base de políticas está vacía: hay que ingerir los documentos.",
        )
    distancia_maxima = get_settings().distancia_maxima
    resultados = [
        ResultadoConsulta(
            consulta=consulta,
            fragmentos=consultar_politicas(
                coleccion, consulta, distancia_maxima=distancia_maxima
            ),
        )
        for consulta in consultas
    ]
    vacias = [r.consulta for r in resultados if not r.fragmentos]
    if vacias:
        mensaje = (
            f"Sin política relevante para: {'; '.join(vacias)}. "
            "No inventen una regla."
        )
    else:
        mensaje = "Todas las consultas encontraron políticas."
    return RespuestaPoliticas(resultados=resultados, mensaje=mensaje)
