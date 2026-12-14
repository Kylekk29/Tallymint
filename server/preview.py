#!/usr/bin/env python3
"""Compatibility for older development scripts. Use python main.py."""
if __package__:
    from .development import (
        DevelopmentServer as PreviewServer,
        development_origin as preview_origin,
        codespaces_application as preview_application,
        local_tls,
        run_development_server as main,
    )
else:
    from development import (
        DevelopmentServer as PreviewServer,
        development_origin as preview_origin,
        codespaces_application as preview_application,
        local_tls,
        run_development_server as main,
    )

if __name__ == "__main__":
    main()
