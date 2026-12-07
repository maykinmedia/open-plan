.. _installation_env_config:

===================================
Environment configuration reference
===================================

.. config-all-params::


.. Environment variables that are not defined in Python code and therefore not automatically
.. picked up by the documentation generation directive

* ``OPENPLAN_PORT``: The port the uWSGI (web server) process binds to in the Docker
  entrypoint (``bin/docker_start.sh``). Defaults to ``8000``.
