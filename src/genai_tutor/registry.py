from pydantic import ValidationError


class RegistryError(Exception):
    pass


class Entry:
    def __init__(self, name, description, input_model, output_model, function):
        self.name = name
        self.description = description
        self.input_model = input_model
        self.output_model = output_model
        self.function = function


class Registry:
    def __init__(self, kind, services):
        self.kind = kind
        self.services = services
        self.entries = {}

    def register(self, name, description, input_model, output_model, function):
        self.entries[name] = Entry(name, description, input_model, output_model, function)

    def describe(self):
        return {name: entry.description for name, entry in self.entries.items()}

    def call(self, name, **arguments):
        if name not in self.entries:
            raise RegistryError(f"{self.kind} inconnu : {name}")
        entry = self.entries[name]
        try:
            data = entry.input_model(**arguments)
            result = entry.output_model.model_validate(entry.function(data, self.services))
        except ValidationError as error:
            self.services.tracer.log(self.kind, name, status="invalid", error=str(error))
            raise RegistryError(f"{self.kind} {name} : données invalides : {error}") from error
        self.services.tracer.log(self.kind, name, status="ok")
        return result
