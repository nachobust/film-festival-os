"""Import every module's models so they register on `Base.metadata`."""

from ffos.modules.accreditation import models as accreditation  # noqa: F401
from ffos.modules.catalogue import models as catalogue  # noqa: F401
from ffos.modules.finance import models as finance  # noqa: F401
from ffos.modules.programming import models as programming  # noqa: F401
from ffos.modules.selection import models as selection  # noqa: F401
from ffos.modules.ticketing import models as ticketing  # noqa: F401
from ffos.modules.venues import models as venues  # noqa: F401
