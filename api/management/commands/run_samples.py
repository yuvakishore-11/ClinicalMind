"""
Management command: python manage.py run_samples

Processes all .txt files in /samples/, runs the full pipeline,
saves to the database, and prints a summary table.
"""
import os
import glob
from django.core.management.base import BaseCommand
from api.pipeline import run_pipeline
from api.models import DischargeAnalysis


class Command(BaseCommand):
    help = "Process sample discharge notes through the ClinicalMind pipeline"

    def add_arguments(self, parser):
        parser.add_argument(
            "--samples-dir",
            default="samples",
            help="Directory containing .txt discharge note files",
        )

    def handle(self, *args, **options):
        samples_dir = options["samples_dir"]
        files = sorted(glob.glob(os.path.join(samples_dir, "*.txt")))

        if not files:
            self.stderr.write(f"No .txt files found in '{samples_dir}'")
            return

        self.stdout.write(self.style.SUCCESS(f"Processing {len(files)} sample(s)...\n"))

        for filepath in files:
            filename = os.path.basename(filepath)
            with open(filepath, "r") as f:
                text = f.read()

            self.stdout.write(f"  -> {filename} ... ", ending="")
            try:
                result = run_pipeline(text)
                provider = os.getenv("LLM_PROVIDER", "openai")
                DischargeAnalysis.objects.create(
                    raw_text=text,
                    llm_provider=provider,
                    **result,
                )
                risk_color = {
                    "high": self.style.ERROR,
                    "medium": self.style.WARNING,
                    "low": self.style.SUCCESS,
                }.get(result["final_risk_level"], str)
                self.stdout.write(
                    risk_color(f"[{result['final_risk_level'].upper()}] {result['diagnosis'][:70]}")
                )
            except Exception as exc:
                self.stdout.write(self.style.ERROR(f"FAILED — {exc}"))

        self.stdout.write(self.style.SUCCESS("\nDone. Check /analyses/ for saved records."))
