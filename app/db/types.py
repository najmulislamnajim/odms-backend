from sqlalchemy import Enum


def str_enum(enum_cls, name: str, length: int = 10) -> Enum:
    """VARCHAR + CHECK enum that stores the value ("dcp"), not the name ("DCP")."""
    return Enum(
        enum_cls,
        native_enum=False,
        create_constraint=True,
        length=length,
        values_callable=lambda e: [m.value for m in e],
        name=name,
    )