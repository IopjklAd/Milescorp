"""Moniteur de disponibilité du fournisseur ESP32.

Tâche asynchrone indépendante qui sonde périodiquement l'ESP32 pour
suivre son état de disponibilité, sa latence et ses reconnexions.

Distinction importante :
- is_available : état actuel (True si la dernière requête a réussi)
- reconnect_count : nombre de transitions offline->online observées
  par l'API (différent du compteur interne du firmware)
"""

import asyncio
import logging
from typing import Any, Optional

from app.config import settings
from app.services.esp32_client import ESP32Client, esp32_client

logger = logging.getLogger("miles.services.device_monitor")


class ESP32Monitor:
    """Moniteur de disponibilité du fournisseur ESP32.

    Sonde périodiquement l'ESP32 et maintient un état mis à jour.
    """

    def __init__(
        self,
        client: ESP32Client,
        poll_interval_seconds: int | None = None,
    ):
        self.client = client
        self.poll_interval = poll_interval_seconds or settings.ESP32_POLL_INTERVAL_SECONDS

        # État actuel
        self.is_available: bool = False
        self.last_success: float | None = None
        self.last_attempt: float | None = None
        self.last_error: str | None = None
        self.latency_ms: float | None = None

        # Compteurs de transitions
        self.consecutive_failures: int = 0
        self.offline_to_online_count: int = 0
        self.online_to_offline_count: int = 0

        # Données du firmware
        self.firmware_version: str | None = None
        self.uptime_ms: int | None = None
        self.free_heap: int | None = None
        self.request_count: int | None = None
        self.firmware_reconnect_count: int | None = None
        self.rssi: int | None = None
        self.wifi_channel: int | None = None

        # Contrôle du cycle de vie
        self._task: asyncio.Task | None = None
        self._running: bool = False

    async def start(self) -> None:
        """Démarre la surveillance périodique."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._monitor_loop())
        logger.info("Surveillance ESP32 démarrée (intervalle: %ds)", self.poll_interval)

    async def stop(self) -> None:
        """Arrête la surveillance."""
        self._running = False
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("Surveillance ESP32 arrêtée")

    async def _monitor_loop(self) -> None:
        """Boucle principale de surveillance."""
        while self._running:
            try:
                await self._poll()
            except Exception as exc:  # noqa: BLE001
                logger.exception("Erreur lors du sondage ESP32: %s", exc)
                self._record_failure(str(exc))

            await asyncio.sleep(self.poll_interval)

    async def _poll(self) -> None:
        """Effectue un sondage de l'ESP32."""
        self.last_attempt = time.monotonic()

        try:
            status = await self.client.status()

            if status.get("online"):
                self._record_success(status)
            else:
                self._record_failure(status.get("last_error", "Erreur inconnue"))

        except Exception as exc:  # noqa: BLE001
            self._record_failure(str(exc))

    def _record_success(self, status: dict) -> None:
        """Enregistre une sonde réussie."""
        was_available = self.is_available
        self.is_available = True
        self.last_success = time.monotonic()
        self.last_error = None  # Effacer l'erreur précédente à la reconnexion
        self.consecutive_failures = 0

        # Mettre à jour les données du firmware
        self.latency_ms = status.get("latency_ms")
        self.firmware_version = status.get("firmware")
        self.uptime_ms = status.get("uptime_ms")
        self.free_heap = status.get("free_heap")
        self.request_count = status.get("request_count")
        self.firmware_reconnect_count = status.get("reconnect_count")
        self.rssi = status.get("rssi")
        self.wifi_channel = status.get("wifi_channel")

        # Détecter une transition offline -> online
        if not was_available:
            self.offline_to_online_count += 1
            logger.info(
                "ESP32 redevenu disponible (IP=%s, RSSI=%s dBm)",
                self.client.host,
                self.rssi,
            )

    def _record_failure(self, error_message: str) -> None:
        """Enregistre un échec de sonde."""
        was_available = self.is_available
        self.is_available = False
        self.last_attempt = time.monotonic()
        self.last_error = error_message
        self.consecutive_failures += 1

        # Détecter une transition online -> offline
        if was_available:
            self.online_to_offline_count += 1
            logger.warning(
                "ESP32 devenu indisponible (IP=%s, erreur=%s)",
                self.client.host,
                error_message,
            )

    def get_status(self) -> dict:
        """Retourne un dictionnaire résumant l'état du moniteur."""
        return {
            "is_available": self.is_available,
            "last_success": self.last_success,
            "last_attempt": self.last_attempt,
            "last_error": self.last_error,
            "latency_ms": self.latency_ms,
            "consecutive_failures": self.consecutive_failures,
            "offline_to_online_count": self.offline_to_online_count,
            "online_to_offline_count": self.online_to_offline_count,
            "firmware_version": self.firmware_version,
            "uptime_ms": self.uptime_ms,
            "free_heap": self.free_heap,
            "request_count": self.request_count,
            "firmware_reconnect_count": self.firmware_reconnect_count,
            "rssi": self.rssi,
            "wifi_channel": self.wifi_channel,
            "is_running": self._running,
        }


# Instance globale du moniteur ESP32
esp32_monitor = ESP32Monitor(client=esp32_client)


import time
