from sqlalchemy import Enum


def _apply_catalog_values(enum_type, catalog_values, catalog_objects):
    enum_type.enums = list(catalog_values)
    for value in enum_type.enums:
        catalog_object = catalog_objects.get(value, value)
        enum_type._valid_lookup.setdefault(value, value)
        enum_type._valid_lookup.setdefault(catalog_object, value)
        enum_type._object_lookup.setdefault(value, catalog_object)


class CatalogEnum(Enum):
    def __init__(
        self,
        enum_class=None,
        catalog_values=None,
        catalog_objects=None,
        **kwargs,
    ):
        enum_arguments = kwargs.pop("_enums", ())
        if enum_class is not None:
            enum_arguments = (enum_class,)
        if catalog_values is None:
            catalog_values = enum_arguments

        self.catalog_values = tuple(catalog_values)
        self.catalog_objects = tuple(catalog_objects or ())
        super().__init__(*enum_arguments, **kwargs)
        self._apply_catalog_values()

    def _apply_catalog_values(self):
        _apply_catalog_values(
            self,
            self.catalog_values,
            dict(self.catalog_objects),
        )

    def adapt(self, cls, **kwargs):
        adapted = super().adapt(cls, **kwargs)
        adapted.catalog_values = tuple(self.catalog_values)
        adapted.catalog_objects = tuple(self.catalog_objects)
        _apply_catalog_values(
            adapted,
            adapted.catalog_values,
            dict(adapted.catalog_objects),
        )
        return adapted


def catalog_enum(enum_class, values, *, catalog_objects=None, **kwargs):
    return CatalogEnum(
        enum_class,
        values,
        catalog_objects=tuple((catalog_objects or {}).items()),
        **kwargs,
    )
