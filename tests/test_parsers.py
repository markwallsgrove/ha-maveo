"""Property-based tests (Hypothesis) for the parsers of the stick's MQTT replies."""

from __future__ import annotations

from typing import Any

from hypothesis import given, strategies as st

from custom_components.maveo import coordinator

_json_value = st.one_of(st.none(), st.booleans(), st.integers(), st.floats(allow_nan=False), st.text(max_size=20))
_number = st.one_of(
    st.integers(min_value=-100_000, max_value=100_000), st.floats(allow_nan=False, allow_infinity=False)
)
_reply = st.dictionaries(st.text(max_size=12), _json_value, max_size=6)


@given(read=st.sampled_from(coordinator._READS), value=_json_value, extra=_reply)
def test_every_read_parses_any_reply_that_carries_its_key(
    read: coordinator._Read, value: object, extra: dict[str, Any]
) -> None:
    updates = read.parse({**extra, read.reply_key: value})

    assert set(updates) <= set(coordinator._EMPTY)


@given(value=_json_value, extra=_reply)
def test_value_read_returns_the_reply_value(value: object, extra: dict[str, Any]) -> None:
    read = coordinator._value({"AtoS_x": 0}, "StoA_x", "key")

    assert read.parse({**extra, "StoA_x": value}) == {"key": value}


@given(value=_json_value, extra=_reply)
def test_flag_read_is_a_bool_or_absent(value: object, extra: dict[str, Any]) -> None:
    read = coordinator._flag({"AtoS_x": 0}, "StoA_x", "key")

    expected = {} if value is None else {"key": bool(value)}
    assert read.parse({**extra, "StoA_x": value}) == expected


@given(status=_json_value, lat=st.one_of(st.none(), _number), lng=st.one_of(st.none(), _number))
def test_gps_is_known_only_with_status_zero_and_a_latitude(status: object, lat: object, lng: object) -> None:
    updates = coordinator._gps({"StoA_gps": status, "lat": lat, "lng": lng})

    if status != 0:
        assert updates == {}
    else:
        assert updates == {"gps_lat": lat, "gps_lng": lng, "has_gps": lat is not None}


@given(status=_json_value, temperature=_number, humidity=_number)
def test_weather_is_in_hundredths_only_with_status_zero(status: object, temperature: float, humidity: float) -> None:
    updates = coordinator._weather({"StoA_weather": status, "temperature": temperature, "humidity": humidity})

    if status != 0:
        assert updates == {}
    else:
        assert updates == {"weather_temperature": temperature / 100, "weather_humidity": humidity / 100}


@given(reply=_reply, text=st.sampled_from(["", "x"]))
def test_indoor_reading_turns_empty_details_into_none(reply: dict[str, Any], text: str) -> None:
    updates = coordinator._indoor_reading({**reply, "name": text, "serial_num": text})

    assert updates["ht_name"] == updates["ht_serial"] == (text or None)
    assert set(updates) <= set(coordinator._EMPTY)
