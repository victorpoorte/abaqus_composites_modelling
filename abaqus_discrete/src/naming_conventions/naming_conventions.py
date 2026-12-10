NAMING_CONVENTION_CONNECTOR = "-"


class NamingConventions:
    NAMING_CONNECTOR = "-"

    @classmethod
    def create_name(cls, names):
        return cls.NAMING_CONNECTOR.join(names)


class PartComponents:
    SURFACE = "Surf"
    EDGE = "Edge"
    CELL = "Cell"
    NODES = "Nodes"
    MESH = "Mesh"
    LINE = "Line"


class ModelComponents:
    SYMMETRY = "Symmetry"
    LOAD = "Load"
    PRESSURE = "Pressure"
    CONCENTRATED = "Concentrated"
    PIN = "Pin"
    XZ = "XZ"
    Y = "Y"
    ROTATION = "Rotation"


def main():
    pass


if __name__ == "__main__":
    main()

# End
