
from imp import reload
import math
from abc import abstractmethod

from abaqus import *
from abaqusConstants import *


import abaqus_scripting.loading
import parts.parts
import parts.tubes


import parts.abaqus_sets

reload(parts.abaqus_sets)
reload(parts.parts)


MODEL_NAME = "Model-1"
JOB_NAME = "Job-1"

NON_LINEAR = OFF
print("Note that non linear is: ", NON_LINEAR)


class Model(object):

    def __init__(self):
        self.name = MODEL_NAME
        self.parts = dict()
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

    def define_lamina(self, material):
        self.model.Material(name=material.name)
        self.model.materials[material.name].Density(
            table=((material.density, ), )
        )
        self.model.materials[material.name].Elastic(
            type=ENGINEERING_CONSTANTS,
            table=((
                material.E1,
                material.E2,
                material.E3,
                material.v12,
                material.v13,
                material.v23,
                material.G12,
                material.G13,
                material.G23
            ), )
        )
        self.materials[material.name] = (
            self.model.materials[material.name]
        )

        return None

    def add_failure_criterion(self, material_name, failure_loads):
        self.model.materials[material_name].HashinDamageInitiation(
            table=((
                failure_loads.fibre_tension,
                failure_loads.fibre_compression,
                failure_loads.matrix_tension,
                failure_loads.matrix_compression, 
                failure_loads.in_plane_shear, 
                failure_loads.in_plane_shear
            ), )
        )

        return None
    
    def add_thermal_expansion_properties(self, material):
        if material.alpha1 is None or material.alpha2 is None:
            return None
        self.model.materials[material.name].Expansion(
            type=ORTHOTROPIC,
            table=((material.alpha1, material.alpha2, material.alpha2), )
        )
        return None

    def create_assembly(self, instance_names, parts):
        self.assembly.DatumCsysByDefault(CARTESIAN)
        for instance_name, part in zip(instance_names, parts):
            self.assembly.Instance(
                name=instance_name, part=part.part, dependent=ON
            )
        
        return None

    def create_reference_point(self, point_name, coordinates):
        self.assembly.ReferencePoint(
            point=(coordinates.x, coordinates.y, coordinates.z)
        )

        # Create set of the reference point
        reference_points = self.assembly.referencePoints
        my_reference_point = reference_points.findAt(
            (coordinates.x, coordinates.y, coordinates.z)
        )
        self.assembly.Set(
            referencePoints=(my_reference_point, ), name=point_name
        )

    def create_cylindrical_coordinate_system(self, name, origin, point1, point2):
        self.assembly.DatumCsysByThreePoints(
            name=name, 
            coordSysType=CYLINDRICAL,
            origin=origin.tuple,
            point1=point1.tuple,
            point2=point2.tuple
        )

    def define_tie_constraint(
        self,
        instance_name,
        constraint_name,
        reference_point_name,
        edge_name,
        u,
        coordinate_system=None
    ):
        import interaction
        region1=self.assembly.sets[reference_point_name]
        region2=self.assembly.instances[instance_name].sets[edge_name]
        self.model.Coupling(
            name=constraint_name,
            controlPoint=region1, 
            surface=region2,
            influenceRadius=WHOLE_SURFACE,
            couplingType=KINEMATIC, 
            localCsys=self.get_coordinate_system(coordinate_system),
            **u
        )

    def create_symmetry_boundary_condition(
        self,
        instance_name,
        constraint_name,
        nodes_set_name,
        x=False,
        y=False,
        z=False,
        step_name="Initial",
        coordinate_system=None,
    ):
        region = (
            self.assembly.instances[instance_name].sets[nodes_set_name]
        )
        localCsys = self.get_coordinate_system(coordinate_system)
        if x:
            self.model.XsymmBC(
                name=constraint_name,
                createStepName=step_name,
                region=region,
                localCsys=localCsys
            )
        if y:
            self.model.YsymmBC(
                name=constraint_name,
                createStepName=step_name,
                region=region,
                localCsys=localCsys
            )
        if z:
            self.model.ZsymmBC(
                name=constraint_name,
                createStepName=step_name,
                region=region,
                localCsys=localCsys
            )

    def create_constraint(
        self, constraint_name, nodes_set_name, u, step_name="Initial", coordinate_system=None
    ):
        region = self.assembly.sets[nodes_set_name]
        self.model.DisplacementBC(
            name=constraint_name,
            createStepName=step_name, 
            region=region,
            amplitude=UNSET,
            distributionType=UNIFORM,
            fieldName='', 
            localCsys=self.get_coordinate_system(coordinate_system),
            **u
        )
    
    def create_constrain_from_part_set(self, constraint_name, instance_name, nodes_set_name, u, step_name="Initial", coordinate_system=None):
        region = self.assembly.instances[instance_name].sets[nodes_set_name]
        self.model.DisplacementBC(
            name=constraint_name,
            createStepName=step_name, 
            region=region,
            amplitude=UNSET,
            distributionType=UNIFORM,
            fieldName='', 
            localCsys=self.get_coordinate_system(coordinate_system),
            **u
        )

    def create_step(self, step_name, previous_step_name="Initial"):
        # type: (str, str) -> None 
        self.model.StaticStep(
            name=step_name,
            previous=previous_step_name, 
            maxNumInc=1000,
            initialInc=0.05,
            minInc=1e-08,
            maxInc=0.1,
            nlgeom=NON_LINEAR
        )

        return None

    def apply_pressure(
        self,
        instance_name,
        surface_name,
        pressure_name,
        step_name,
        magnitude
    ):
        # type: (str, str, str, str, float) -> None
        region = (
            self.assembly.instances[instance_name].surfaces[surface_name]
        )
        self.model.Pressure(
            name=pressure_name,
            createStepName=step_name, 
            region=region,
            distributionType=UNIFORM,
            field='',
            magnitude=magnitude, 
            amplitude=UNSET
        )

        return None

    def apply_moment(
        self, moment_name, step_name, reference_point_name, magnitude, coordinate_system=None,
    ):
        # type: (str, str, str, float, str) -> None
        region = self.assembly.sets[reference_point_name]
        self.model.Moment(
            name=moment_name,
            createStepName=step_name, 
            region=region,
            cm3=magnitude,
            distributionType=UNIFORM,
            field='', 
            localCsys=self.get_coordinate_system(coordinate_system)
        )

        return None

    def apply_concentrated_force(
        self, load_name, step_name, reference_point_name, value, coordinate_system=None,
    ):  
        # type: (str, str, str, float, str) -> None
        region = (
            self.assembly.sets[reference_point_name]
        )
        self.model.ConcentratedForce(
            name=load_name, 
            createStepName=step_name,
            region=region,
            cf2=value, 
            distributionType=UNIFORM,
            field='',
            localCsys=self.get_coordinate_system(coordinate_system)
        )

    def apply_thermal_field(self, instance_name, set_name, step_name, load_name, magnitude):

        # Define the initial state
        region = self.assembly.instances[instance_name].sets[set_name]
        self.model.Temperature(
            name=load_name, 
            createStepName=step_name,
            region=region,
            distributionType=UNIFORM, 
            crossSectionDistribution=CONSTANT_THROUGH_THICKNESS,
            magnitudes=(magnitude, )
        )

    def define_composite_field_output(
        self, step_name, field_name, instance_name, layup_name
    ):
        # type: (str, str, str, str) -> None
        import step
        my_layup = "{instance_name}.{layup_name}".format(
            instance_name=instance_name, layup_name=layup_name
        )
        self.model.FieldOutputRequest(
            name=field_name, 
            createStepName=step_name,
            variables=(
                'S', 'E', 'LE', 
                "HSNFCCRT","HSNFTCRT","HSNMCCRT","HSNMTCRT"
            ),
            layupNames=(my_layup, ),
            layupLocationMethod=ALL_LOCATIONS,
            rebar=EXCLUDE
        )

        return None

    def create_job(self, job_name, cpu):
        mdb.Job(
            name=job_name,
            model=self.name,
            description='',
            type=ANALYSIS,
            atTime=None,
            waitMinutes=0,
            waitHours=0,
            queue=None,
            memory=90,
            memoryUnits=PERCENTAGE,
            getMemoryFromAnalysis=True,
            explicitPrecision=SINGLE,
            nodalOutputPrecision=SINGLE,
            echoPrint=OFF,
            modelPrint=OFF,
            contactPrint=OFF,
            historyPrint=OFF,
            userSubroutine='',
            scratch='',
            resultsFormat=ODB,
            multiprocessingMode=DEFAULT,
            numCpus=cpu,
            numDomains=cpu,
            numGPUs=0
        )

    def create_input_file(self, job_name):
        mdb.jobs[job_name].writeInput(consistencyChecking=OFF)

    def get_coordinate_system(self, coordinate_system):
        if coordinate_system is None:
            return None
        datum_id = self.assembly.features[coordinate_system].id
        return self.assembly.datums[datum_id]

    @abstractmethod
    def define_interactions(self, *args, **kwargs):
        pass

    @abstractmethod
    def define_boundary_conditions(self, *args, **kwargs):
        pass

    @abstractmethod
    def define_loading(self, *args, **kwargs):
        pass

    @abstractmethod
    def define_outputs(self, *args, **kwargs):
        pass


class TubeModel(Model):

    def __init__(self, tube):
        super(TubeModel, self).__init__()
        self.tube = tube
        self.parts["tube"] = tube

        return None

    def create_assembly(self):
        instance_names = [self.tube.name]
        parts = [self.tube]
        return super(TubeModel, self).create_assembly(
            instance_names, parts
        )

    def define_interactions(self):

        # The interaction to be defined in the shell tube model is the 
        # open end of the cylindrical body where normally the end caps
        # of the pressure vessel are located. This is achieved by 
        # creating a reference point and connecting the edge nodes to 
        # this reference point

        # Create reference point
        self.loading_point_name = "Loading-Point"
        coordinates = parts.abaqus_sets.Coordinates(0, self.tube.length, 0)
        self.create_reference_point(
            self.loading_point_name, coordinates
        )

        # Define the tie constraint
        u = {
            "u1": OFF, "u2": ON, "u3": ON, "ur1": OFF, "ur2": OFF, "ur3": ON
        }
        self.define_tie_constraint(
            self.tube.name,
            "Tie-Constraint",
            self.loading_point_name,
            parts.parts.PartComponents.CONNECTOR.join([parts.parts.PartComponents.NODES, parts.tubes.TubeSets.END_CAP]), u
        )

        return None

    def define_boundary_conditions(self):

        # The boundary conditions created in the current are the 
        # symmetry constraints where the cuts of the tube are made, and
        # the roller support for the reference point created in the 
        # interactions method.
        
        #  Apply symmetry boundary conditions
        self.create_symmetry_boundary_condition(
            self.tube.name,
            parts.tubes.TubeSets.SYM_Z_UPPER,
            parts.parts.PartComponents.CONNECTOR.join([parts.parts.PartComponents.NODES, parts.tubes.TubeSets.SYM_Z_UPPER]),
            z=True,
        )
        self.create_symmetry_boundary_condition(
            self.tube.name,
            parts.tubes.TubeSets.SYM_Z_LOWER,
            parts.parts.PartComponents.CONNECTOR.join([parts.parts.PartComponents.NODES, parts.tubes.TubeSets.SYM_Z_LOWER]),
            z=True,
        )
        self.create_symmetry_boundary_condition(
            self.tube.name,
            parts.tubes.TubeSets.SYM_Y,
            parts.parts.PartComponents.CONNECTOR.join([parts.parts.PartComponents.NODES, parts.tubes.TubeSets.SYM_Y]),
            y=True,
        )
        
        # Apply roller to loading point
        u = {   
            "u1": SET, "u2": UNSET, "u3": SET,
            "ur1": SET, "ur2": SET,  "ur3": UNSET
        }
        self.create_constraint(
            "Roller-Y", self.loading_point_name, u
        )

    def compute_extension_load(self, pressure):
        # type: (float) -> float
        return self.tube.inner_radius ** 2 * math.pi / 2 * pressure

    def define_loading(self, loading):
        # type: (abaqus_scripting.loading.Loading) -> None

        self.step_name = loading.step_name
        self.create_step(self.step_name)
        if loading.pressure != 0:
            self.apply_pressure(
                self.tube.name,
                self.tube.faces[0].surf_set_name,
                loading.pressure_name,
                self.step_name,
                loading.pressure
            )
        
        if loading.moment != 0:
            self.apply_moment(
                loading.moment_name,
                self.step_name,
                self.loading_point_name,
                loading.moment / 2  # The load is to be halved due to symmetry,
            )
        
        # The actual extension load is to be halved, as only halve 
        # the vessel is modelled.

        extension_load = loading.extension_load / 2
        # The extension load originating from the pressure loading is
        # added to the load as well.
        extension_load += self.compute_extension_load(loading.pressure)
        
        if extension_load != 0:
            self.apply_concentrated_force(
                loading.extension_name,
                self.step_name,
                self.loading_point_name,
                extension_load
            )
        
        if loading.initial_temperature is not None and loading.final_temperature is not None:
            self.apply_thermal_field(
                self.tube.name,
                self.tube.name,
                "Initial",
                loading.initial_temperature_field_name,
                loading.initial_temperature
            )
            self.apply_thermal_field(
                self.tube.name,
                self.tube.name,
                self.step_name,
                loading.final_temperature_field_name,
                loading.final_temperature
            )

    def define_outputs(self):
        for layup in self.tube.layups:
            field_name = layup + "-Output"
            self.define_composite_field_output(
                self.step_name,
                field_name,
                self.tube.name,
                layup
            )

    def create_job(self, job_name=JOB_NAME):
        self.job_name = job_name
        cpu = 1
        return super(TubeModel, self).create_job(
            self.job_name, cpu
        )

    def create_input_file(self):
        return super(TubeModel, self).create_input_file(
            self.job_name
        )


class TubeModelCylindricalCoordinates(TubeModel):
    cylindrical_coordinate_system = "Cylindrical"

    def create_assembly(self):
        super(TubeModelCylindricalCoordinates, self).create_assembly()
        self.create_coordinate_system()

        return None

    def define_interactions(self):
        self.define_loading_point_interaction()
        self.define_pin_point_interaction()

    def define_loading_point_interaction(self):
        # Create reference point
        self.loading_point_name = "Loading-RP"
        coordinates = parts.abaqus_sets.Coordinates(0, self.tube.length, 0)
        self.create_reference_point(
            self.loading_point_name, coordinates
        )

        # Define the tie constraint
        u = {
            "u1": OFF, "u2": ON, "u3": ON, "ur1": OFF, "ur2": ON, "ur3": ON
        }
        self.define_tie_constraint(
            self.tube.name,
            "Tie-Loading",
            self.loading_point_name,
            parts.parts.PartComponents.CONNECTOR.join(
                [parts.parts.PartComponents.NODES, parts.tubes.TubeSets.END_CAP]
            ),
            u,
            coordinate_system=self.cylindrical_coordinate_system
        )

    def define_pin_point_interaction(self):

        # Create reference point
        self.pin_point_name = "Pin-RP"
        coordinates = parts.abaqus_sets.Coordinates(0, 0, 0)
        self.create_reference_point(
            self.pin_point_name, coordinates
        )

        # Define the tie constraint
        u = {
            "u1": OFF, "u2": ON, "u3": ON, "ur1": OFF, "ur2": OFF, "ur3": OFF
        }
        self.define_tie_constraint(
            self.tube.name,
            "Tie-Pin",
            self.pin_point_name,
            parts.tubes.TubeSets.PIN_IN_SYMMETRY,
            u,
            coordinate_system=self.cylindrical_coordinate_system
        )
    
    def create_coordinate_system(self):
        origin = parts.abaqus_sets.Coordinates(0, 0, 0)
        point1 = parts.abaqus_sets.Coordinates(-1, 0, 0)
        point2 = parts.abaqus_sets.Coordinates(0, 0, 1)
        self.create_cylindrical_coordinate_system(
            self.cylindrical_coordinate_system, origin, point1, point2
        )

    def define_boundary_conditions(self):

        # The boundary conditions created in the current are the 
        # symmetry constraints where the cuts of the tube are made, and
        # the roller support for the reference point created in the 
        # interactions method.
        
        #  Apply symmetry boundary conditions
        self.create_symmetry_boundary_condition(
            self.tube.name,
            parts.tubes.TubeSets.SYM_Z_UPPER,
            parts.parts.PartComponents.CONNECTOR.join([parts.parts.PartComponents.NODES, parts.tubes.TubeSets.SYM_Z_UPPER]),
            y=True,
            coordinate_system=self.cylindrical_coordinate_system
        )
        self.create_symmetry_boundary_condition(
            self.tube.name,
            parts.tubes.TubeSets.SYM_Z_LOWER,
            parts.parts.PartComponents.CONNECTOR.join([parts.parts.PartComponents.NODES, parts.tubes.TubeSets.SYM_Z_LOWER]),
            y=True,
            coordinate_system=self.cylindrical_coordinate_system
        )
        self.create_symmetry_boundary_condition(
            self.tube.name,
            parts.tubes.TubeSets.SYM_Y,
            parts.parts.PartComponents.CONNECTOR.join([parts.parts.PartComponents.NODES, parts.tubes.TubeSets.SYM_Y]),
            z=True,
            coordinate_system=self.cylindrical_coordinate_system
        )
        
        # Apply roller to loading point
        u = {   
            "u1": SET, "u2": SET, "u3": UNSET,
            "ur1": SET, "ur2": SET,  "ur3": SET
        }
        self.create_constraint(
            "Roller-Y", self.loading_point_name, u, coordinate_system=self.cylindrical_coordinate_system
        )

        # Apply pin to lower symmetry
        u = {   
            "u1": SET, "u2": SET, "u3": SET,
            "ur1": SET, "ur2": SET,  "ur3": SET
        }
        self.create_constraint(
            "Pin-Lower-Symmetry", self.pin_point_name, u, coordinate_system=self.cylindrical_coordinate_system
        )

        # Apply no rotation to free end
        u = {   
            "u1": UNSET, "u2": UNSET, "u3": UNSET,
            "ur1": UNSET, "ur2": SET,  "ur3": UNSET
        }
        self.create_constrain_from_part_set(
            "Free-End-Bending",
            self.tube.name,
            parts.parts.PartComponents.CONNECTOR.join([parts.parts.PartComponents.NODES, parts.tubes.TubeSets.END_CAP]),
            u,
            coordinate_system=self.cylindrical_coordinate_system
        )

    def apply_concentrated_force(
        self, load_name, step_name, reference_point_name, value, coordinate_system=None,
    ):  
        # type: (str, str, str, float, str) -> None
        region = (
            self.assembly.sets[reference_point_name]
        )
        self.model.ConcentratedForce(
            name=load_name, 
            createStepName=step_name,
            region=region,
            cf3=value, 
            distributionType=UNIFORM,
            field='',
            localCsys=self.get_coordinate_system(coordinate_system)
        )

    def define_loading(self, loading):
        # type: (abaqus_scripting.loading.Loading) -> None

        self.step_name = loading.step_name
        self.create_step(self.step_name)
        if loading.pressure != 0:
            self.apply_pressure(
                self.tube.name,
                self.tube.faces[0].surf_set_name,
                loading.pressure_name,
                self.step_name,
                loading.pressure
            )
        
        if loading.moment != 0:
            self.apply_moment(
                loading.moment_name,
                self.step_name,
                self.loading_point_name,
                loading.moment / 2,  # The load is to be halved due to symmetry
                self.cylindrical_coordinate_system
            )
        
        # The actual extension load is to be halved, as only halve 
        # the vessel is modelled.

        extension_load = loading.extension_load / 2
        # The extension load originating from the pressure loading is
        # added to the load as well.
        extension_load += self.compute_extension_load(loading.pressure)
        
        if extension_load != 0:
            self.apply_concentrated_force(
                loading.extension_name,
                self.step_name,
                self.loading_point_name,
                extension_load,
                self.cylindrical_coordinate_system,
            )
        
        if loading.initial_temperature is not None and loading.final_temperature is not None:
            self.apply_thermal_field(
                self.tube.name,
                self.tube.name,
                "Initial",
                loading.initial_temperature_field_name,
                loading.initial_temperature
            )
            self.apply_thermal_field(
                self.tube.name,
                self.tube.name,
                self.step_name,
                loading.final_temperature_field_name,
                loading.final_temperature
            )


def main():
    pass


if __name__ == "__main__":
    main()


# End
