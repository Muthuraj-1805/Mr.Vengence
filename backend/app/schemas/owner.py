from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, SecretStr, StringConstraints, model_validator


def valid_timezone(value: str) -> str:
    try:
        ZoneInfo(value)
    except (ValueError, ZoneInfoNotFoundError) as exc:
        raise ValueError("Use an IANA timezone") from exc
    return value


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
Language = Annotated[str, StringConstraints(pattern=r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$", max_length=24)]
Timezone = Annotated[str, StringConstraints(max_length=64), AfterValidator(valid_timezone)]
DateFormat = Literal["YYYY-MM-DD", "DD/MM/YYYY", "MM/DD/YYYY"]
TimeFormat = Literal["24h", "12h"]
Password = Annotated[SecretStr, Field(min_length=12, max_length=128)]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class PasswordPair(Payload):
    password: Password
    confirmation: Password

    @model_validator(mode="after")
    def validate_confirmation(self):
        if self.password != self.confirmation:
            raise ValueError("Passwords must match")
        return self


class Setup(PasswordPair):
    bootstrap_secret: Annotated[SecretStr, Field(max_length=256)]
    username: Annotated[str, StringConstraints(to_lower=True, pattern=r"^[a-z0-9][a-z0-9_.-]{2,31}$")]
    display_name: Name
    email: Annotated[str, StringConstraints(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")] | None = None


class Login(Payload):
    username: Annotated[str, Field(max_length=128)]
    password: Annotated[SecretStr, Field(max_length=128)]


class PasswordChange(PasswordPair):
    current_password: Annotated[SecretStr, Field(max_length=128)]


class LocalePreferences(Payload):
    language: Language = "en"
    timezone: Timezone = "UTC"
    date_format: DateFormat = "YYYY-MM-DD"
    time_format: TimeFormat = "24h"


class Profile(LocalePreferences):
    display_name: Name
    preferred_name: ShortText | None = None
    biography: Annotated[str, StringConstraints(max_length=2000)] | None = None
    professional_role: ShortText | None = None


class Preferences(LocalePreferences):
    display_name: Name = "ALTER"
    theme: Literal["obsidian", "contrast"] = "obsidian"
    security_notifications: bool = True
    idle_minutes: Annotated[int, Field(ge=5, le=240)] = 30


class ProfilePatch(Profile):
    display_name: Name = "ALTER"


