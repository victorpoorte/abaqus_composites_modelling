from abaqus import mdb  # type: ignore
from abaqusConstants import OFF, CARTESIAN, ON  # type: ignore

from src.abaqus_support_functions import (
    create_job,
    create_lamina_material,
    create_step,
    define_composite_field_output,
    write_input_file,
)


MODEL_NAME = "Model-1"
JOB_NAME = "Job-1"
STEP_NAME = "Loading"
NON_LINEAR = OFF

print("Note that non linear is: ", NON_LINEAR)


class AbaqusModel(object):

    def __init__(self, model_name=MODEL_NAME, step_name=STEP_NAME):
        # type: (str, str) -> None
        self.name = model_name
        self.step_name = step_name
        self.instances = list()
        self.materials = dict()
        self.sets = dict()
        self.surfaces = dict()

        return None

    @property
    def assembly(self):
        return self.model.rootAssembly

    @property
    def model(self):
        return mdb.models[self.name]

    def create_material(self, material):
        create_lamina_material(self.model, material)

    def define_interactions(self, *args, **kwargs):
        pass

    def apply_boundary_conditions(self, boundaries):
        for boundary in boundaries:
            boundary.apply(self.model)

    def apply_loading(self, loading):
        for load in loading:
            load.apply(self.model)

    def define_outputs(self):
        self.define_composite_outputs()

    def define_composite_outputs(self):
        for instance in self.instances:
            for layup in instance.part.compositeLayups.keys():
                define_composite_field_output(
                    self.model, self.step_name, instance.name, layup
                )

        return None

    def create_step(self, previous_step_name="Initial"):
        # type: (str) -> None
        create_step(self.model, self.step_name, NON_LINEAR, previous_step_name)

        return None

    def create_assembly(self, instance_names, parts):
        self.assembly.DatumCsysByDefault(CARTESIAN)
        for instance_name, part in zip(instance_names, parts):
            instance = self.assembly.Instance(
                name=instance_name, part=part.part, dependent=ON
            )
            self.instances.append(instance)

        return self.assembly

    def create_job(self, job_name=JOB_NAME, cpu=1):
        self.job_name = job_name
        self.job = create_job(self.model.name, self.job_name, cpu)
        return self.job

    def write_input_file(self):
        write_input_file(self.job_name)


def main():
    pass


if __name__ == "__main__":
    main()


# End
