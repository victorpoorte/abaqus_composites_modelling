import math

from abaqus import mdb  # type: ignore
from abaqusConstants import (  # type: ignore
    STANDALONE,
    XYPLANE,
    XZPLANE,
    YZPLANE,
    CYLINDRICAL,
    THREE_D,
    DEFORMABLE_BODY,
    SIDE1,
    LAMINA,
    SHELL,
    MIDDLE_SURFACE,
    OFF,
    SIMPSON,
    DEFAULT,
    UNIFORM,
    GRADIENT,
    FROM_SECTION,
    GLOBAL,
    ROTATION_NONE,
    AXIS_3,
    SPECIFY_THICKNESS,
    SPECIFY_ORIENT,
    FINER,
    SINGLE,
    ON,
    CARTESIAN,
    ALL_LOCATIONS,
    EXCLUDE,
    UNSET,
    SET,
    ANALYSIS,
    PERCENTAGE,
    ODB,
    DISCRETE,
    ROTATION_ANGLE,
    EDGE,
    AXIS_1,
    STACK_3,
    SURFACE,
)

from naming_conventions.part_components import PartComponents
from naming_conventions.naming_conventions import NamingConventions


def create_plate(part_name, width, length, model):
    sketch = model.ConstrainedSketch(name="__profile__", sheetSize=1000.0)
    sketch.setPrimaryObject(option=STANDALONE)
    sketch.rectangle(
        point1=(-length / 2, -width / 2), point2=(length / 2.0, width / 2.0)
    )
    plate = model.Part(name=part_name, dimensionality=THREE_D, type=DEFORMABLE_BODY)
    plate.BaseShell(sketch=sketch)

    return plate


def create_revolved_plate(part_name, length, radius, rotation_angle, model):
    sketch = model.ConstrainedSketch(name="__profile__", sheetSize=1000.0)
    geometry = sketch.geometry
    sketch.setPrimaryObject(option=STANDALONE)
    sketch.ConstructionLine(point1=(0.0, -500.0), point2=(0.0, 500.0))
    sketch.FixedConstraint(entity=geometry[2])
    sketch.Line(point1=(radius, length / 2.0), point2=(radius, -length / 2.0))
    sketch.VerticalConstraint(entity=geometry[3], addUndoState=False)
    part = model.Part(name=part_name, dimensionality=THREE_D, type=DEFORMABLE_BODY)
    part.BaseShellRevolve(sketch=sketch, angle=rotation_angle, flipRevolveDirection=OFF)
    sketch.unsetPrimaryObject()


def create_plate_partition(model, part, reference_edge_name, line_coordinates):

    edge = part.sets[reference_edge_name].edges[0]
    transform = part.MakeSketchTransform(
        sketchPlane=part.faces[0],
        sketchUpEdge=edge,
        sketchPlaneSide=SIDE1,
        origin=(0.0, 0.0, 0.0),
    )
    sketch = model.ConstrainedSketch(
        name="__profile__", transform=transform, sheetSize=1060.5, gridSpacing=26.51
    )
    for point1, point2 in line_coordinates:
        sketch.Line(point1=point1, point2=point2)
    part.PartitionFaceBySketch(sketchUpEdge=edge, faces=part.faces, sketch=sketch)
    del model.sketches["__profile__"]


def create_edge_set_by_coordinates(part, set_name, coordinates):
    part.Set(edges=locate_items(part.edges, coordinates), name=set_name)


def create_lamina_material(model, material):
    model.Material(name=material.name)
    model.materials[material.name].Elastic(type=LAMINA, table=material.table)


def create_laminate(part, layup_name, plies):
    import regionToolset  # type: ignore

    region = regionToolset.Region(faces=part.faces)
    compositeLayup = part.CompositeLayup(
        name=layup_name,
        description="",
        elementType=SHELL,
        offsetType=MIDDLE_SURFACE,
        symmetric=False,
        thicknessAssignment=FROM_SECTION,
    )
    compositeLayup.Section(
        preIntegrate=OFF,
        integrationRule=SIMPSON,
        thicknessType=UNIFORM,
        poissonDefinition=DEFAULT,
        temperature=GRADIENT,
        useDensity=OFF,
    )
    compositeLayup.ReferenceOrientation(
        orientationType=GLOBAL,
        localCsys=None,
        fieldName="",
        additionalRotationType=ROTATION_NONE,
        angle=0.0,
        axis=AXIS_3,
    )

    for i, ply in enumerate(plies, 1):
        compositeLayup.CompositePly(
            suppressed=False,
            plyName="Ply-" + str(i),
            region=region,
            material=ply.material,
            thicknessType=SPECIFY_THICKNESS,
            thickness=ply.thickness,
            orientationType=SPECIFY_ORIENT,
            orientationValue=ply.orientation,
            additionalRotationType=ROTATION_NONE,
            additionalRotationField="",
            axis=AXIS_3,
            angle=0.0,
            numIntPoints=3,
        )

    return compositeLayup


def set_composite_reference_orientation(composite_layup, surface, edge):
    # type: (object, str, str) -> None
    """Method to set the reference orientation of a composite. This is
    to define the reference coordinate system, by means of a reference
    surface and reference edge.

    Args:
        composite_layup (object): Abaqus composite layup object.
        surface_name (str): Name of the reference surface, should be a defined surface.
        reference_edge_name (str): Name of the reference edge, should be a defined set.

    Returns:
        None
    """
    composite_layup.ReferenceOrientation(
        orientationType=DISCRETE,
        localCsys=None,
        additionalRotationType=ROTATION_ANGLE,
        angle=0.0,
        additionalRotationField="",
        axis=AXIS_3,
        stackDirection=STACK_3,
        normalAxisDefinition=SURFACE,
        normalAxisRegion=surface,
        normalAxisDirection=AXIS_3,
        flipNormalDirection=True,
        primaryAxisDefinition=EDGE,
        primaryAxisRegion=edge,
        primaryAxisDirection=AXIS_1,
        flipPrimaryDirection=False,
    )

    return None


def seed_edges(part, edge_names, seed_size):
    edges = list()
    for name in edge_names:
        edges += part.sets[name].edges
    part.seedEdgeBySize(
        edges=edges, size=seed_size, deviationFactor=0.1, constraint=FINER
    )


def seed_edge(part, edge_name, seed_size, seed_number):
    if seed_number is not None:
        raise NotImplementedError()
    if isinstance(seed_size, tuple):
        return seed_biased_edges(part, edge_name, seed_size[0], seed_size[1])
    return seed_edge_by_size(part, edge_name, seed_size)


def seed_edge_by_size(part, edge_name, seed_size):
    part.seedEdgeBySize(
        edges=part.sets[edge_name].edges,
        size=seed_size,
        deviationFactor=0.1,
        constraint=FINER,
    )

    return None


def seed_biased_edges(part, edge_name, max_size, min_size):

    # There only way to determine the bias direction of the edges is by selecting
    # end1Edges and end2Edges. Two lists are created, the orientation of the
    # edges is checked, then assigned to the biases.
    part_vertices = part.vertices
    end1Edges = list()
    end2Edges = list()
    for edge in part.sets[edge_name].edges:
        x_cords = [part_vertices[vertix].pointOn[0][0] for vertix in edge.getVertices()]
        if x_cords[0] < x_cords[-1]:
            end1Edges.append(edge)
        else:
            end2Edges.append(edge)
    part.seedEdgeByBias(
        biasMethod=SINGLE,
        end1Edges=end1Edges,
        end2Edges=end2Edges,
        minSize=min_size,
        maxSize=max_size,
        constraint=FINER,
    )

    return None


def generate_mesh(part):
    part.generateMesh()


def create_node_set_bounding_box(part, name, bounding_box):
    nodes = part.nodes.getByBoundingBox(*bounding_box)
    part.Set(nodes=nodes, name=name)


def create_assembly(model):
    assembly = model.rootAssembly
    assembly.DatumCsysByDefault(CARTESIAN)

    return assembly


def add_instances_to_assembly(assembly, instance_names, parts):
    for instance_name, part in zip(instance_names, parts):
        assembly.Instance(name=instance_name, part=part, dependent=ON)


def get_number_of_nodes_from_set(model, instance_name, node_set_name):
    return len(
        get_nodes_region_from_assembly_set(model, instance_name, node_set_name).nodes
    )


def get_nodes_region_from_assembly_set(model, instance_name, node_set_name):
    return model.rootAssembly.instances[instance_name].sets[node_set_name]


def get_nodes_from_assembly_set(model, instance_name, node_set_name):
    return get_nodes_region_from_assembly_set(model, instance_name, node_set_name).nodes


def create_step(
    model,
    name,
    nlgeom,
    previous_step_name="Initial",
    max_num_inc=1000,
    initial_inc=0.05,
    min_inc=1e-8,
    max_inc=1,
):
    model.StaticStep(
        name=name,
        previous=previous_step_name,
        maxNumInc=max_num_inc,
        initialInc=initial_inc,
        minInc=min_inc,
        maxInc=max_inc,
        nlgeom=nlgeom,
    )


def define_composite_field_output(model, step_name, instance_name, layup_name):
    import step  # type: ignore

    my_layup = "{instance_name}.{layup_name}".format(
        instance_name=instance_name, layup_name=layup_name
    )
    field_name = "{instance_name}-{layup_name}-Output".format(
        instance_name=instance_name, layup_name=layup_name
    )
    model.FieldOutputRequest(
        name=field_name,
        createStepName=step_name,
        variables=("S", "E", "LE", "HSNFCCRT", "HSNFTCRT", "HSNMCCRT", "HSNMTCRT"),
        layupNames=(my_layup,),
        layupLocationMethod=ALL_LOCATIONS,
        rebar=EXCLUDE,
    )


def apply_concentrated_load(
    model, name, step, instance_name, node_set_name, modulus, direction, datum=None
):
    load = {
        cf: 0 if direction != axis else modulus
        for cf, axis in [("cf1", "x"), ("cf2", "y"), ("cf3", "z")]
    }
    model.ConcentratedForce(
        name=name,
        createStepName=step,
        region=get_nodes_region_from_assembly_set(model, instance_name, node_set_name),
        distributionType=UNIFORM,
        field="",
        localCsys=datum,
        **load
    )


def apply_displacement_boundary(
    model, region, name, step_name, set_boundaries, datum=None
):
    boundary = {
        "u1": UNSET,
        "u2": UNSET,
        "u3": UNSET,
        "ur1": UNSET,
        "ur2": UNSET,
        "ur3": UNSET,
    }
    for key in set_boundaries:
        boundary[key] = SET

    model.DisplacementBC(
        name=name,
        createStepName=step_name,
        region=region,
        distributionType=UNIFORM,
        fieldName="",
        localCsys=datum,
        **boundary
    )


def locate_items(items, coordinates):
    if len(coordinates) == 3:
        if not isinstance(coordinates[0], tuple):
            return items.findAt((coordinates,))
    return items.findAt(*coordinates)


def create_edge_surface(part, name, coordinates):
    part.Surface(side1Edges=locate_items(part.edges, coordinates), name=name)


def create_face_surface_set(part, name, faces):
    part.Surface(side1Faces=faces, name=name)


def apply_edge_loading(model, name, step_name, region, magnitude):
    model.ShellEdgeLoad(
        name=name,
        createStepName=step_name,
        region=region,
        magnitude=magnitude,
        distributionType=UNIFORM,
        field="",
        localCsys=None,
    )


def create_job(model_name, job_name, cpu):
    return mdb.Job(
        name=job_name,
        model=model_name,
        description="",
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
        userSubroutine="",
        scratch="",
        resultsFormat=ODB,
        multiprocessingMode=DEFAULT,
        numCpus=cpu,
        numDomains=cpu,
        numGPUs=0,
    )


def assign_element_type(part, region, element_types):
    part.setElementType(regions=region, elemTypes=element_types)


def get_nodes_from_set(part, set_name):
    return part.sets[set_name].nodes


def create_nodes_set_from_set(part, set_name):
    part.Set(
        name=NamingConventions.create_name([PartComponents.NODES, set_name]),
        nodes=get_nodes_from_set(part, set_name),
    )


def write_input_file(job_name):
    mdb.jobs[job_name].writeInput()


def get_number_of_nodes_from_instance_set(model, instance_name, node_set_name):
    return len(get_nodes_from_assembly_set(model, instance_name, node_set_name))


def create_plane_by_offset(part, name, offset, reference_plane):
    planes = {"xy": XYPLANE, "yz": YZPLANE, "xz": XZPLANE}
    plane = part.DatumPlaneByPrincipalPlane(
        principalPlane=planes[reference_plane], offset=offset
    )
    part.features.changeKey(fromName=plane.name, toName=name)

    return plane


def partition_face_by_plane(part, faces, plane):
    part.PartitionFaceByDatumPlane(datumPlane=plane, faces=faces)


def create_plane_by_rotation(part, name, angle, reference_plane, axis):
    plane = part.DatumPlaneByRotation(
        plane=reference_plane, axis=axis, angle=math.degrees(angle)
    )
    part.features.changeKey(fromName=plane.name, toName=name)

    return plane


def get_rotation_axis(part):
    for _, value in part.datums.items():
        if hasattr(value, "direction"):
            return value


def get_coordinate_system(datums):
    # for key, value in datums.items():
    #     if hasattr(value, "coordSysType"):
    #         print(key, value, dir(value))
    #         print(type(CYLINDRICAL.name))
    #         print((value == CYLINDRICAL.name))
    for _, value in datums.items():
        if hasattr(value, "coordSysType"):
            return value


def create_cylindrical_coordinate_system(part, name):
    return part.DatumCsysByThreePoints(
        name=name,
        coordSysType=CYLINDRICAL,
        origin=(0.0, 0.0, 0.0),
        point1=(1.0, 0.0, 0.0),
        point2=(1.0, 0.0, 1.0),
    )


def apply_pressure(
    model, name, surface_name, instance_name, magnitude, step_name="Loading"
):
    region = model.rootAssembly.instances[instance_name].surfaces[surface_name]
    model.Pressure(
        name=name,
        createStepName=step_name,
        region=region,
        distributionType=UNIFORM,
        field="",
        magnitude=magnitude,
        amplitude=UNSET,
    )


def main():
    pass


if __name__ == "__main__":
    main()


# End
