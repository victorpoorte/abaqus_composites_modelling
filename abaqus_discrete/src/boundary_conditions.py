from abc import abstractmethod

from abaqus_support_functions import (
    apply_displacement_boundary,
    get_nodes_region_from_assembly_set,
)


class BoundaryCondition(object):
    @abstractmethod
    def apply(self, model):
        pass


class DisplacementBC(BoundaryCondition):
    def __init__(
        self,
        name,
        instance_name,
        set_name,
        set_boundaries,
        datum=None,
        step_name="Initial",
    ):
        self.name = name
        self.instance_name = instance_name
        self.set_name = set_name
        self.set_boundaries = set_boundaries
        self.step_name = step_name
        self.datum = datum

    def get_region(self, model):
        return get_nodes_region_from_assembly_set(
            model, self.instance_name, self.set_name
        )

    def apply(self, model):
        apply_displacement_boundary(
            model,
            self.get_region(model),
            self.name,
            self.step_name,
            self.set_boundaries,
            self.datum,
        )


def main():
    pass


if __name__ == "__main__":
    main()


# End
