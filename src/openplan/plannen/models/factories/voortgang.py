import factory

from openplan.plannen.models.voortgang import Voortgang


class VoortgangFactory(factory.django.DjangoModelFactory):
    naam = factory.Sequence(lambda n: f"Voortgang {n}")

    class Meta:
        model = Voortgang
