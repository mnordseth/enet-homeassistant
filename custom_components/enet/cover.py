"""Enet Smart Home cover / blinds support"""

import logging
from homeassistant.components.cover import (
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
    CoverServiceArgument,
)

from custom_components.enet.enet_data.enums import ChannelApplicationMode, ChannelTypeFunctionName
from .entity import EnetBaseChannelEntity
from .aioenet import ActuatorChannel

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    """Add Enet cover devices from a config entry"""
    hub = entry.runtime_data

    supported_app_modes = [
        ChannelApplicationMode.BLINDS
    ]

    for device in hub.devices:
        for channel in device.channels:
            if isinstance(channel, ActuatorChannel) and channel.application_mode in supported_app_modes:
                async_add_entities([EnetCover(channel)])
    _LOGGER.debug("Finished async setup()")


class EnetCover(EnetBaseChannelEntity, CoverEntity):
    """A representation of an Enet Smart Home cover / blinds channel"""

    def __init__(self, channel):
        super().__init__(channel)

        self._operation_mode = channel.get_operation_mode()

        self._attr_supported_features = (
            CoverEntityFeature.OPEN
            | CoverEntityFeature.CLOSE
            | CoverEntityFeature.SET_POSITION
            | CoverEntityFeature.STOP
        )
        match self._operation_mode:
            case "BLINDS":
                self._attr_supported_features |= (
                    CoverEntityFeature.OPEN_TILT
                    | CoverEntityFeature.CLOSE_TILT
                    | CoverEntityFeature.SET_TILT_POSITION
                    | CoverEntityFeature.STOP_TILT
                )
                self._attr_device_class = CoverDeviceClass.BLIND
            case "SHUTTER":
                self._attr_device_class = CoverDeviceClass.SHADE
            case "MARQUEE":
                self._attr_device_class = CoverDeviceClass.AWNING

    @property
    def is_closed(self) -> bool | None:
        """
        Determine if the cover is fully closed.

        Returns:
            bool: True if the cover is fully closed, False otherwise, None if unknown.
        """
        current_value = self.channel.get_current_value(ChannelTypeFunctionName.COVER_POSITION)
        if current_value is None:
            return None
        return current_value == 100

    @property
    def current_cover_position(self) -> int | None:
        """Return current position of cover.

        None is unknown, 0 is fully closed, 100 is fully open.
        """

        current_value = self.channel.get_current_value(ChannelTypeFunctionName.COVER_POSITION)
        if current_value is None:
            return None
        return 100 - current_value

    @property
    def current_cover_tilt_position(self):
        """Return current position of cover tilt.

        None is unknown, 0 is fully closed, 100 is fully open.
        """
        if self._operation_mode == "BLINDS":
            current_value = self.channel.get_current_value(ChannelTypeFunctionName.TILT_POSITION)
            if current_value is not None:
                return 100 - current_value

        return None

    async def async_close_cover(self, **kwargs) -> None:
        """Close the cover."""
        await self.channel.set_value(ChannelTypeFunctionName.UP_DOWN, True)
        self.async_write_ha_state()

    async def async_open_cover(self, **kwargs) -> None:
        """Open the cover."""
        await self.channel.set_value(ChannelTypeFunctionName.UP_DOWN, False)
        self.async_write_ha_state()

    async def async_set_cover_position(self, **kwargs) -> None:
        """Move the cover to a specific position."""
        enet_position = 100 - kwargs[CoverServiceArgument.POSITION]
        await self.channel.set_value(ChannelTypeFunctionName.COVER_POSITION, enet_position)
        self.async_write_ha_state()

    async def async_stop_cover(self, **kwargs) -> None:
        """Stop the cover."""
        await self.channel.set_value(ChannelTypeFunctionName.STOP)
        self.async_write_ha_state()

    async def async_open_cover_tilt(self, **kwargs) -> None:
        """Open the cover tilt."""
        await self.channel.set_value(ChannelTypeFunctionName.TILT_POSITION, 0)
        self.async_write_ha_state()

    async def async_close_cover_tilt(self, **kwargs) -> None:
        """Close the cover tilt."""
        await self.channel.set_value(ChannelTypeFunctionName.TILT_POSITION, 100)
        self.async_write_ha_state()

    async def async_set_cover_tilt_position(self, **kwargs) -> None:
        """Move the cover tilt to a specific position."""
        enet_tilt_position = 100 - kwargs[CoverServiceArgument.TILT_POSITION]
        await self.channel.set_value(ChannelTypeFunctionName.TILT_POSITION, enet_tilt_position)
        self.async_write_ha_state()

    async def async_stop_cover_tilt(self, **kwargs) -> None:
        """Stop the cover tilt."""
        await self.async_stop_cover(**kwargs)
