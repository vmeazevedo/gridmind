"""Retry transient errors, restarting interrupted transfers from byte zero."""

from time import sleep

import requests


TRANSIENT = {408, 429, 500, 502, 503, 504}


def fetch(url, *, timeout, destination=None):
    for attempt in range(3):
        try:
            with requests.get(url, timeout=timeout, stream=destination is not None) as response:
                response.raise_for_status()
                if destination is None:
                    return response.json()
                with destination.open("wb") as output:
                    for block in response.iter_content(256 * 1024):
                        output.write(block)
                return
        except requests.HTTPError as error:
            if error.response is None or error.response.status_code not in TRANSIENT or attempt == 2:
                raise
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError):
            if attempt == 2:
                raise
        sleep(2 ** attempt)
