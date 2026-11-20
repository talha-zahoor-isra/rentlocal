from django.core.management.base import BaseCommand

from apps.categories.models import Category

DEFAULTS = [
    ("Tools", "Power and hand tools"),
    ("Cameras & electronics", "Cameras, projectors, audio gear"),
    ("Events & parties", "Chairs, tents, decorations, sound systems"),
    ("Outdoor & camping", "Tents, sleeping bags, paddleboards"),
    ("Bikes & vehicles", "Bicycles, scooters and similar"),
    ("Generators & power", "Generators, inverters, extension reels"),
]


class Command(BaseCommand):
    help = "Create the starter categories if missing. Safe to re-run; never changes or deletes existing rows."

    def handle(self, *args, **options):
        created = sum(Category.objects.get_or_create(name=n, defaults={"description": d})[1] for n, d in DEFAULTS)
        self.stdout.write(f"{created} categories created, {len(DEFAULTS) - created} already existed.")
