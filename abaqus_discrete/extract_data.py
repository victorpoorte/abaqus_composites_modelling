# Do not delete the following import lines
from abaqus import *
from abaqusConstants import *
from odbAccess import *
import visualization

import csv


class DataSchema:
    PATH_NAME = "path_name"
    VARIABLE = "variable"
    IP = "ip"
    VALUE = "value"
    LOCATION = "location"


def radial_node_sorter(nodes):
    return nodes


def coordinate_sorter(nodes, coordinate):
    coordinates = {"x": 0, "y": 1, "z": 2}
    nodes.sort(key=lambda x: x.coordinates[coordinates[coordinate]])

    return nodes


def x_coordinate_sorter(nodes):
    return coordinate_sorter(nodes, "x")


def y_coordinate_sorter(nodes):
    return coordinate_sorter(nodes, "y")


def get_sorter(set_name):
    if "TRAVERSE" in set_name:
        return x_coordinate_sorter
    if "LONGITUDINAL" in set_name:
        return y_coordinate_sorter


def sort_nodes(nodes, set_name):
    return get_sorter(set_name)(nodes)


def create_abaqus_extraction_path(name, instance_name, nodes):
    session.Path(name=name, type=NODE_LIST, expression=((instance_name, nodes),))

    return name


def extract_path_data(path_name, variable, component):
    return session.XYDataFromPath(
        name="XY-Data-New",
        path=session.paths[path_name],
        includeIntersections=False,
        shape=DEFORMED,
        labelType=NORM_DISTANCE,
        projectOntoMesh=False,
        pathStyle=PATH_POINTS,
        numIntervals=10,
        projectionTolerance=0,
        removeDuplicateXYPairs=True,
        variable=(
            variable,
            INTEGRATION_POINT,
            ((COMPONENT, variable + component),),
        ),
    )


def create_path_name(extraction_set):
    return extraction_set.split("EXTRACTION-")[-1]


def define_extraction_nodes(assembly, instance_name, extraction_set):
    return list(
        assembly.instances[instance_name].nodeSets[extraction_set.upper()].nodes
    )


def create_tuple_of_node_labels(nodes):
    return tuple(node.label for node in nodes)


def set_up_session(job_file):
    odb = session.openOdb(job_file + ".odb")
    session.viewports["Viewport: 1"].setValues(displayedObject=odb)
    assembly = odb.rootAssembly
    return odb, assembly


def define_nodes_extraction_sets(instance_name, assembly):
    node_sets = dict(assembly.instances[instance_name].nodeSets)
    return [set_key for set_key in node_sets if "NODES-EXTRACTION" in set_key]


def extract_path_normalised_distances(path_data, number_of_nodes):
    return [node_value[0] for node_value in path_data[:number_of_nodes]]


def extract_instance(assembly):
    name = assembly.instances.keys()[0]
    return name, assembly.instances[name]


def determine_number_of_integration_points(instance):
    return len(instance.elements[0].sectionCategory.sectionPoints)


def write_data_to_file(data, filename):
    with open(filename + ".csv", "wb") as file:
        writer = csv.DictWriter(file, data[0].keys())
        writer.writeheader()
        writer.writerows(data)


def extract_path_values(number_of_section_points, number_of_nodes, path_data):
    return [
        (i + 1, [node_value[1] for node_value in path_data[i : i + number_of_nodes]])
        for i in range(number_of_section_points)
    ]


def extract_fe_data(number_of_section_points, components, variables, extraction_nodes):
    return [
        {
            DataSchema.PATH_NAME: path_name,
            DataSchema.VARIABLE: variable + component,
            DataSchema.IP: section_point + 1,
            DataSchema.LOCATION: path_data[i + section_point * len(nodes)][0],
            DataSchema.VALUE: path_data[i + section_point * len(nodes)][1],
        }
        for path_name, nodes in extraction_nodes
        for variable in variables
        for component in components
        for path_data in [extract_path_data(path_name, variable, component)[0]]
        for section_point in range(number_of_section_points)
        for i, _ in enumerate(nodes)
    ]


def extract_data(
    job_file_name="revolved",
    file_name=None,
    components=["11", "22", "12"],
    variables=["E", "S"],
):

    _, assembly = set_up_session(job_file_name)
    instance_name, instance = extract_instance(assembly)
    number_of_section_points = determine_number_of_integration_points(instance)

    extraction_nodes = [
        (
            create_path_name(extraction_set),
            create_tuple_of_node_labels(
                sort_nodes(
                    define_extraction_nodes(assembly, instance_name, extraction_set),
                    extraction_set,
                )
            ),
        )
        for extraction_set in define_nodes_extraction_sets(instance_name, assembly)
    ]

    for path_name, nodes in extraction_nodes:
        create_abaqus_extraction_path(path_name, instance_name, nodes)

    data = extract_fe_data(
        number_of_section_points, components, variables, extraction_nodes
    )

    file_name = file_name if file_name is not None else "results_" + job_file_name
    write_data_to_file(data, file_name)


if __name__ == "__main__":
    extract_data()


# End
