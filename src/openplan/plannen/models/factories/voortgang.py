import factory

from ..voortgang import Voortgang


class VoortgangFactory(factory.django.DjangoModelFactory):
    naam = factory.Faker("word")
    omschrijving = factory.Faker("sentence")

    class Meta:
        model = Voortgang
