from sqlalchemy import Enum


class CatalogEnum(Enum):
    def __init__(self, enum_class=None, catalog_values=None, **kwargs):
        enum_arguments = kwargs.pop("_enums", ())
        if enum_class is not None:
            enum_arguments = (enum_class,)
        if catalog_values is None:
            catalog_values = enum_arguments

        self.catalog_values = tuple(catalog_values)
        super().__init__(*enum_arguments, **kwargs)
        self._apply_catalog_values()

    def _apply_catalog_values(self):
        self.enums = list(self.catalog_values)
        for value in self.enums:
            self._valid_lookup.setdefault(value, value)
            self._object_lookup.setdefault(value, value)

    def adapt(self, cls, **kwargs):
        adapted = super().adapt(cls, **kwargs)
        adapted.catalog_values = tuple(self.catalog_values)
        adapted.enums = list(self.catalog_values)
        for value in adapted.enums:
            adapted._valid_lookup.setdefault(value, value)
            adapted._object_lookup.setdefault(value, value)
        return adapted


def catalog_enum(enum_class, values, **kwargs):
    return CatalogEnum(enum_class, values, **kwargs)
