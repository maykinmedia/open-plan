import uuid

import factory
from factory.helpers import post_generation

from ..positietype import PositieType


class PositieTypeFactory(factory.django.DjangoModelFactory):
    uuid = factory.LazyFunction(uuid.uuid4)
    naam = factory.Sequence(lambda n: f"PositieType {n}")

    class Meta:
        model = PositieType

    @post_generation
    def configuraties(self, create, extracted, **kwargs):
        if not create or not extracted:
            return
        self.configuraties.add(*extracted)
