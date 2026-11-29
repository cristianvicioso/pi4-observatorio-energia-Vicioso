"""Peticiones HTTP que devuelven JSON, con reintentos ante fallas de red o del servidor."""
import time

import requests

from src import config
from src.utils.logger import log


def http_json(metodo: str, url: str, reintentos: int | None = None, **kwargs) -> dict:
    """Hace la peticion (GET, POST...) y devuelve el JSON de la respuesta.

    Si falla (sin red, timeout, error 5xx o respuesta que no es JSON) espera
    5, 10, 15... segundos y vuelve a intentar, hasta config.HTTP_REINTENTOS veces.
    Los kwargs (json=, params=, headers=...) pasan tal cual a requests.
    """
    reintentos = reintentos or config.HTTP_REINTENTOS
    kwargs.setdefault("timeout", config.HTTP_TIMEOUT)
    for intento in range(1, reintentos + 1):
        try:
            respuesta = requests.request(metodo, url, **kwargs)
            respuesta.raise_for_status()
            return respuesta.json()
        except (requests.RequestException, ValueError) as error:
            if intento == reintentos:
                raise RuntimeError(f"{metodo} {url} fallo tras {reintentos} intentos: {error}") from error
            espera = 5 * intento
            log(f"   intento {intento} fallo ({error}); reintento en {espera} s")
            time.sleep(espera)
    return {}
