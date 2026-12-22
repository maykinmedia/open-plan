import uuid

import factory

from ..positie import Positie
from .configuratie import ConfiguratieFactory
from .domein import DomeinFactory
from .positietype import PositieTypeFactory
from .subject import SubjectFactory


class PositieFactory(factory.django.DjangoModelFactory):
    uuid = factory.LazyFunction(uuid.uuid4)
    subject = factory.SubFactory(SubjectFactory)
    positietype = factory.SubFactory(PositieTypeFactory)
    naam = factory.Sequence(lambda n: f"Positie {n}")

    class Meta:
        model = Positie

    @factory.lazy_attribute
    def domein(self):
        if self.positietype._state.adding:
            return DomeinFactory.build()

        configuratie = self.positietype.configuraties.first()
        if configuratie is None:
            configuratie = ConfiguratieFactory.create()
            self.positietype.configuraties.add(configuratie)
        return configuratie.domein
