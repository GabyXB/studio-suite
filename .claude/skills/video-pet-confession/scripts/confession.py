"""Pet confession builder. Commands and timing marks come from the shared builder, video-common/scripts/film_builder.py:

    uv run python .claude/skills/video-pet-confession/scripts/confession.py plan|stills|video|check <folder> [--shot 07 --at 0,0.5] [--shots 01-06]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / 'video-common' / 'scripts'))
import film_builder  # noqa: E402

film_builder.ASSETS, film_builder.PAGE, film_builder.__doc__ = HERE.parents[1] / 'assets', 'pet.html', __doc__
film_builder.LIMITS = {'shot': (1.2, 2.6), 'pace': (1.5, 3.0), 'longest': 3.2, 'length': (30, 55)}  # slower than the first films: the user found them rushed

if __name__ == '__main__': film_builder.main()
