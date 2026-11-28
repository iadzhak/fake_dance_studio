from dataclasses import dataclass


@dataclass
class Teacher:
    id: int
    name: str
    surname: str

    @property
    def full_name(self) -> str:
        return f'{self.name} {self.surname}'
