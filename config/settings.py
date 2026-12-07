from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Centralized configuration loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    data_dir: Path = Path("data")
    duckdb_path: Path = Path("data/warehouse/ar_macro.duckdb")
    start_date: str = "2018-01-01"
    http_timeout_seconds: int = 20
    log_level: str = "INFO"

    # Public API base URLs
    bcra_base_url: str = "https://api.bcra.gob.ar/estadisticas/v4.0"
    argentinadatos_base_url: str = "https://api.argentinadatos.com/v1"
    datos_gob_base_url: str = "https://apis.datos.gob.ar/series/api/series/"

    # BCRA v4.0 Monetary Variable IDs
    bcra_variables: dict[int, str] = {
        1: "reservas_internacionales_musd",
        5: "tipo_cambio_mayorista_a3500",
        7: "tasa_badlar_privados_tna",
        15: "base_monetaria_mars",
    }

    # datos.gob.ar INDEC IPC Nivel General Nacional (base dic-2016 = 100)
    indec_ipc_series_id: str = "148.3_INIVELNAL_DICI_M_26"

    @property
    def resolved_data_dir(self) -> Path:
        return self.data_dir if self.data_dir.is_absolute() else PROJECT_ROOT / self.data_dir

    @property
    def bronze_dir(self) -> Path:
        return self.resolved_data_dir / "bronze"

    @property
    def resolved_duckdb_path(self) -> Path:
        return (
            self.duckdb_path
            if self.duckdb_path.is_absolute()
            else PROJECT_ROOT / self.duckdb_path
        )

    @property
    def dbt_project_dir(self) -> Path:
        return PROJECT_ROOT / "dbt_project"


settings = Settings()
