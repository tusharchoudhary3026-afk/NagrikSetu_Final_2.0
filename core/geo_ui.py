"""Streamlit cascading selectors backed by the editable geography JSON file."""
import streamlit as st

from .geo import STAFF_ROLES, area_options, configure_staff_location


def render_geography_picker(prefix: str, *, key_suffix: str = "",
                            allow_unknown: bool = False) -> tuple[str, str, str] | tuple[None, None, None]:
    options = area_options()
    state_codes = list(options)
    display_states = ([None] + state_codes) if allow_unknown else state_codes
    state_code = st.selectbox("State", display_states,
                              format_func=lambda code: "Outside listed service areas" if code is None else options[code]["name"],
                              key=f"{prefix}-state{key_suffix}")
    if state_code is None:
        return None, None, None
    cities = options[state_code]["cities"]
    city_codes = list(cities)
    display_cities = ([None] + city_codes) if allow_unknown else city_codes
    city_code = st.selectbox("City / district", display_cities,
                             format_func=lambda code: "Outside listed service areas" if code is None else cities[code]["name"],
                             key=f"{prefix}-city-{state_code}{key_suffix}")
    if city_code is None:
        return state_code, None, None
    areas = cities[city_code]["areas"]
    area_codes = list(areas)
    display_areas = ([None] + area_codes) if allow_unknown else area_codes
    area_code = st.selectbox("Area / ward / locality", display_areas,
                             format_func=lambda code: "Outside listed service areas" if code is None else areas[code],
                             key=f"{prefix}-area-{city_code}{key_suffix}")
    return state_code, city_code, area_code


def render_staff_area_sidebar(user: dict) -> None:
    """Keep the existing staff area-selection action available across pages."""
    if not user or user.get("role") not in STAFF_ROLES:
        return

    with st.sidebar:
        st.divider()
        expanded = not st.session_state.get("staff-area-configured", False)
        with st.expander(":material/location_on: Choose your service area", expanded=expanded):
            st.caption("Your complaint list and dashboard totals follow the service areas selected here.")
            selected = render_geography_picker("staff-area-select")
            if st.button("Show complaints from this location", key="staff-area-select-submit",
                         width="stretch"):
                try:
                    outcome = configure_staff_location(user, *selected)
                    st.session_state["staff-active-area-label"] = (
                        f"{outcome['area_name']} · {outcome['city_name']}, {outcome['state_name']}"
                    )
                    st.session_state["staff-area-configured"] = True
                    st.rerun()
                except (ValueError, PermissionError) as exc:
                    st.error(str(exc))
