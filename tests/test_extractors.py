import httpx
import respx

from config.settings import settings
from src.extract.argentinadatos import (
    extract_country_risk,
    extract_fx_quotes,
    extract_inflation_monthly,
)
from src.extract.bcra import extract_bcra_series
from src.extract.datos_gob import extract_indec_ipc
from src.extract.http_client import APIClient


@respx.mock
def test_extract_bcra_series_handles_pagination() -> None:
    route = respx.get(f"{settings.bcra_base_url}/Monetarias/1").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": 200,
                "metadata": {"resultset": {"count": 2, "offset": 0, "limit": 1000}},
                "results": [
                    {
                        "idVariable": 1,
                        "detalle": [
                            {"fecha": "2026-11-25", "valor": 48748.0},
                            {"fecha": "2026-11-24", "valor": 48819.0},
                        ],
                    }
                ],
            },
        )
    )

    with APIClient() as client:
        df = extract_bcra_series(
            client,
            start_date="2026-11-01",
            end_date="2026-11-30",
            variables={1: "reservas_internacionales_musd"},
        )

    assert route.called
    assert len(df) == 2
    assert set(df.columns) >= {"variable_id", "variable_name", "fecha", "valor", "ingested_at"}
    assert df["variable_name"].iloc[0] == "reservas_internacionales_musd"


@respx.mock
def test_extract_fx_quotes_filters_by_start_date() -> None:
    respx.get(f"{settings.argentinadatos_base_url}/cotizaciones/dolares").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"casa": "blue", "compra": 100.0, "venta": 105.0, "fecha": "2017-12-31"},
                {"casa": "blue", "compra": 1675.0, "venta": 1695.0, "fecha": "2026-11-30"},
                {"casa": "oficial", "compra": 1580.0, "venta": 1630.0, "fecha": "2026-11-30"},
            ],
        )
    )

    with APIClient() as client:
        df = extract_fx_quotes(client, start_date="2018-01-01")

    assert len(df) == 2
    assert (df["fecha"] >= "2018-01-01").all()


@respx.mock
def test_extract_inflation_and_country_risk() -> None:
    respx.get(f"{settings.argentinadatos_base_url}/finanzas/indices/inflacion").mock(
        return_value=httpx.Response(200, json=[{"fecha": "2026-10-31", "valor": 2.2}])
    )
    respx.get(f"{settings.argentinadatos_base_url}/finanzas/indices/riesgo-pais").mock(
        return_value=httpx.Response(200, json=[{"fecha": "2026-11-27", "valor": 960}])
    )

    with APIClient() as client:
        df_inf = extract_inflation_monthly(client, start_date="2020-01-01")
        df_risk = extract_country_risk(client, start_date="2020-01-01")

    assert len(df_inf) == 1
    assert df_inf["valor"].iloc[0] == 2.2
    assert len(df_risk) == 1
    assert df_risk["valor"].iloc[0] == 960


@respx.mock
def test_extract_indec_ipc() -> None:
    respx.get(settings.datos_gob_base_url).mock(
        return_value=httpx.Response(
            200,
            json={
                "data": [
                    ["2026-09-01", 12514.15],
                    ["2026-10-01", 12785.93],
                ]
            },
        )
    )

    with APIClient() as client:
        df = extract_indec_ipc(client, start_date="2026-01-01")

    assert len(df) == 2
    assert list(df["ipc_index"]) == [12514.15, 12785.93]


@respx.mock
def test_extract_indec_ipc_falls_back_on_server_error() -> None:
    respx.get(settings.datos_gob_base_url).mock(return_value=httpx.Response(521))
    respx.get(f"{settings.argentinadatos_base_url}/finanzas/indices/inflacion").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"fecha": "2026-08-31", "valor": 10.0},
                {"fecha": "2026-09-30", "valor": 5.0},
            ],
        )
    )

    with APIClient() as client:
        df = extract_indec_ipc(client, start_date="2026-01-01")

    assert len(df) == 2
    assert list(df["fecha"]) == ["2026-08-01", "2026-09-01"]
    assert list(df["ipc_index"]) == [110.0, 115.5]
    assert (df["source"] == "argentinadatos_inflacion_fallback").all()
