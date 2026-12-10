from abc import abstractmethod

from abaqus_support_functions import (
    apply_concentrated_load,
    apply_edge_loading,
    apply_pressure,
    get_number_of_nodes_from_instance_set,
)


class BoundaryCondition(object):
    @abstractmethod
    def apply(self, model):
        pass


class ConcentratedLoad:
    def __init__(
        self,
        name,
        instance_name,
        step_name,
        node_set_name,
        magnitude,
        direction,
        datum=None,
    ):
        self.name = name
        self.instance_name = instance_name
        self.step_name = step_name
        self.node_set_name = node_set_name
        self.magnitude = magnitude
        self.direction = direction
        self.datum = datum

    def apply(self, model):
        apply_concentrated_load(
            model,
            self.name,
            self.step_name,
            self.instance_name,
            self.node_set_name,
            self.define_load_per_node(model),
            self.direction,
            self.datum,
        )

    def define_load_per_node(self, model):
        return self.magnitude / self.determine_number_of_nodes(model)

    def determine_number_of_nodes(self, model):
        return get_number_of_nodes_from_instance_set(
            model, self.instance_name, self.node_set_name
        )


class LineLoad:
    def __init__(self, name, instance_name, step_name, set_name, magnitude):
        self.name = name
        self.step_name = step_name
        self.instance_name = instance_name
        self.magnitude = magnitude
        self.set_name = set_name

    def get_region(self, model):
        return model.rootAssembly.instances[self.instance_name].surfaces[self.set_name]

    def apply(self, model):
        apply_edge_loading(
            model,
            self.name,
            self.step_name,
            self.get_region(model),
            self.magnitude,
        )


class Pressure:

    def __init__(self, name, instance_name, step_name, set_name, magnitude):
        self.name = name
        self.step_name = step_name
        self.instance_name = instance_name
        self.magnitude = magnitude
        self.set_name = set_name

    def get_region(self, model):
        return model.rootAssembly.instances[self.instance_name].surfaces[self.set_name]

    def apply(self, model):
        apply_pressure(
            model,
            self.name,
            self.set_name,
            self.instance_name,
            self.magnitude,
            self.step_name,
        )


def main():
    pass


if __name__ == "__main__":
    main()


# End
