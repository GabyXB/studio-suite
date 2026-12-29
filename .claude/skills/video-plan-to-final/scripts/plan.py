"""Plan-to-final builder. Same commands and timing marks as the pet package, whose builder it reuses:

    uv run python .claude/skills/video-plan-to-final/scripts/plan.py plan|stills|video|check <folder> [--shot 07 --at 0,0.5] [--shots 01-06]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402

film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = HERE.parents[1] / 'assets', 'plan.html', __doc__
film_builder.LIMITS = {'shot': (1.6, 3.4), 'pace': (1.4, 3.0), 'longest': 4.5}

if __name__ == '__main__': film_builder.main()
