"""
Whatever sequence of validated writes (model full_clean / admin form) runs:
  I1  a positietype's configuraties span at most one domein
  I2  a positie's domein is its positietype's domein (if the type has one)
  I3  all posities of one positietype share one domein
"""

import itertools

from django.core.exceptions import ValidationError
from django.db import transaction
from django.test import TestCase

from hypothesis import settings, strategies as st
from hypothesis.stateful import (
    RuleBasedStateMachine,
    invariant,
    rule,
    run_state_machine_as_test,
)

from openplan.plannen.admin.positietype import PositieTypeAdminForm
from openplan.plannen.models import Configuratie, Domein, Positie, PositieType
from openplan.plannen.models.factories.subject import SubjectFactory

N_DOMEIN, N_CONFIG, N_TYPE, N_SUBJECT = 2, 3, 2, 2
_naam = itertools.count()


def idx(n: int) -> st.SearchStrategy[int]:
    return st.integers(0, n - 1)


def save_validated(obj) -> None:
    try:
        obj.full_clean()
    except ValidationError:
        return
    with transaction.atomic():
        obj.save()


class DomeinMachine(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self._atomic = transaction.atomic()
        self._atomic.__enter__()
        self.domeinen = [Domein.objects.create(naam=f"D{i}") for i in range(N_DOMEIN)]
        self.configs = [
            Configuratie.objects.create(
                naam=f"C{i}", domein=self.domeinen[i % N_DOMEIN]
            )
            for i in range(N_CONFIG)
        ]
        self.types = [PositieType.objects.create(naam=f"T{i}") for i in range(N_TYPE)]
        self.subjects = [SubjectFactory() for _ in range(N_SUBJECT)]

    def teardown(self):
        transaction.set_rollback(True)
        self._atomic.__exit__(None, None, None)

    def pick_positie(self, data):
        posities = list(Positie.objects.order_by("naam"))
        return data.draw(st.sampled_from(posities)) if posities else None

    @rule(s=idx(N_SUBJECT), t=idx(N_TYPE), d=idx(N_DOMEIN))
    def create_positie(self, s, t, d):
        save_validated(
            Positie(
                subject=self.subjects[s],
                positietype=self.types[t],
                domein=self.domeinen[d],
                naam=f"P{next(_naam)}",
            )
        )

    @rule(data=st.data(), t=idx(N_TYPE))
    def change_positietype(self, data, t):
        if p := self.pick_positie(data):
            p.positietype = self.types[t]
            save_validated(p)

    @rule(data=st.data())
    def delete_positie(self, data):
        if p := self.pick_positie(data):
            p.delete()

    @rule(t=idx(N_TYPE), cs=st.sets(idx(N_CONFIG)))
    def set_configuraties(self, t, cs):
        positietype = self.types[t]
        form = PositieTypeAdminForm(
            instance=positietype,
            data={
                "naam": positietype.naam,
                "status": positietype.status,
                "configuraties": [str(self.configs[c].pk) for c in sorted(cs)],
            },
        )
        if form.is_valid():
            form.save()

    @rule(c=idx(N_CONFIG), d=idx(N_DOMEIN))
    def change_configuratie_domein(self, c, d):
        config = Configuratie.objects.get(pk=self.configs[c].pk)
        config.domein = self.domeinen[d]
        save_validated(config)

    def type_domeinen(self):
        return {
            t.pk: set(t.configuraties.values_list("domein_id", flat=True))
            for t in PositieType.objects.all()
        }

    @invariant()
    def i1_type_has_at_most_one_domein(self):
        for t, ds in self.type_domeinen().items():
            assert len(ds) <= 1, (t, ds)

    @invariant()
    def i2_positie_domein_matches_type(self):
        tds = self.type_domeinen()
        for p in Positie.objects.all():
            assert tds[p.positietype_id] <= {p.domein_id}, (
                p.naam,
                tds[p.positietype_id],
            )

    @invariant()
    def i3_posities_of_a_type_share_a_domein(self):
        for t in PositieType.objects.all():
            ds = set(t.posities.values_list("domein_id", flat=True))
            assert len(ds) <= 1, (t.naam, ds)


class DomeinMachineTest(TestCase):
    def test_machine(self):
        run_state_machine_as_test(
            DomeinMachine,
            settings=settings(max_examples=100, stateful_step_count=25, deadline=None),
        )
