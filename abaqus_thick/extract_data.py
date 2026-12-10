import csv
from abc import abstractmethod

from abaqus import *
from abaqusConstants import *

COMPONENTS = ["11", "22", "33", "12", "13", "23"]


def open_odb(filepath):
    return session.openOdb(filepath)


def close_odb(odb):
    odb.close()


def extract_frames(odb, step_name):
    return odb.steps[step_name].frames


def define_center(odb, instance_name, set_name):
    # When the part is converted to instance the names are capitalized
    instance = instance_name.upper()
    set = set_name.upper()
    return odb.rootAssembly.instances[instance].elementSets[set]


def define_no_integration_points(frame, center):
    no_stress_tensors = len(
        frame.fieldOutputs["S"]
        .getSubset(region=center, position=INTEGRATION_POINT)
        .values
    )
    # For shells two needs to be deducted, as the element has two
    # additional integration points
    no_integration_points = no_stress_tensors - 2
    return no_integration_points


class DataExtractor:
    @abstractmethod
    def extract_data(self, frame, center, variable, layer):
        pass

    def _extract_data(self, frame, center, variable):
        # One needs to loop over the different integration points to
        # extract the values
        data = [
            value.data
            for value in frame.fieldOutputs[variable]
            .getSubset(region=center, position=INTEGRATION_POINT)
            .values
        ]
        # frame.fieldOutputs[variable]
        return data


class FailureModeExtractor(DataExtractor):
    def extract_data(self, frame, center, variable, layer):
        data = self._extract_data(frame, center, variable)
        return {"{}".format(variable): data[layer]}


class ShellTensorExtractor(DataExtractor):
    def extract_data(self, frame, center, variable, layer):
        data = self._extract_data(frame, center, variable)
        return {
            "{}{}".format(variable, component): value
            for component, value in zip(COMPONENTS, data[layer])
        }


class TimeExtractor(DataExtractor):
    def extract_data(self, frame, center, variable, layer):
        return {"time": frame.frameValue}


class IntegrationPointExtractor(DataExtractor):
    def extract_data(self, frame, center, variable, layer):
        return {"integration_point": layer + 1}


class ElementSetNameExtractor(DataExtractor):
    def extract_data(self, frame, center, variable, layer):
        return {"set_name": center.name}


class ShellExtractorFactory:
    def get_extractor(self, variable):
        if variable == "time":
            return TimeExtractor()
        if variable == "integration_point":
            return IntegrationPointExtractor()
        if variable in ["S", "LE", "E"]:
            return ShellTensorExtractor()
        if "HSN" in variable:
            return FailureModeExtractor()
        if variable == "set_name":
            return ElementSetNameExtractor()

        raise ValueError("Unsupported variable")


def save_data(data, filename):
    with open(filename, "w") as file:
        writer = csv.DictWriter(
            file, fieldnames=data[0].keys(), delimiter=";", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(data)


def extract_data():
    odb_filepath = "Job-1.odb"
    odb = open_odb(odb_filepath)

    step_name = "Loading"
    frames = extract_frames(odb, step_name)

    instance_name = "Tube"
    sets = odb.rootAssembly.instances[instance_name.upper()].elementSets
    extraction_sets = filter(lambda x: "Extract".upper() in x, sets.keys())
    centers = [
        define_center(odb, instance_name, set_name)
        for set_name in extraction_sets
    ]

    # This works, but I would like the results to be transposed
    # and saved in lists
    variables = ["time", "integration_point", "S", "E", "set_name"]
    data = [
        {
            k: v
            for variable in variables
            for k, v in ShellExtractorFactory()
            .get_extractor(variable)
            .extract_data(frame, center, variable, layer)
            .items()
        }
        for center in centers
        for frame in frames
        for layer in range(define_no_integration_points(frames[0], center))
    ]

    filename = "results.csv"
    save_data(data, filename)

    close_odb(odb)


def main():
    extract_data()


if __name__ == "__main__":
    main()


# End
