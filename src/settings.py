"""Load project configurations from .env files or from the command line.

Provides easy access to paths and credentials used in the project.
Meant to be used as an imported module.

If `settings.py` is run on its own, it will create the appropriate
directories.

For information about the rationale behind decouple and this module,
see https://pypi.org/project/python-decouple/

Note that decouple mentions that it will help to ensure that
the project has "only one configuration module to rule all your instances."
This is achieved by putting all the configuration into the `.env` file.
You can have different sets of variables for difference instances,
such as `.env.development` or `.env.production`. You would only
need to copy over the settings from one into `.env` to switch
over to the other configuration, for example.


Example
-------
Create a file called `myexample.py` with the following content:
```
from settings import config
DATA_DIR = config("DATA_DIR")

print(f"Using DATA_DIR: {DATA_DIR}")
```
and run
```
>>> python myexample.py --DATA_DIR=/path/to/data
/path/to/data
```
and compare to
```
>>> export DATA_DIR=/path/to/other
>>> python myexample.py
/path/to/other
```

"""

import getpass
import sys
from datetime import datetime
from pathlib import Path
from platform import system

from decouple import config as _config


def find_all_caps_cli_vars(argv=sys.argv):
    """Find all command line arguments that are all caps.

    Find all command line arguments that are all caps and defined
    with a long option, for example, --DATA_DIR or --MANUAL_DATA_DIR.
    When that option is found, the value of the option is returned.

    For example, if the command line is:
    ```
    python settings.py --DATA_DIR=/path/to/data --MANUAL_DATA_DIR=/path/to/manual_data
    ```
    Then the function will return:
    ```
    {'DATA_DIR': '/path/to/data', 'MANUAL_DATA_DIR': '/path/to/manual_data'}
    ```

    For example:
    ```
    >>> argv = [
        '/opt/homebrew/Caskroom/mambaforge/base/envs/ftsf/lib/python3.12/site-packages/ipykernel_launcher.py',
        '--f=/Users/jbejarano/Library/Jupyter/runtime/kernel-v37ea18e94713e364855d5610175b766ee99909eab.json',
        '--DATA_DIR=/path/to/data',
        '--MANUAL_DATA_DIR=/path/to/manual_data'
    ]
    >>> cli_vars = find_all_caps_cli_vars(argv)
    >>> cli_vars
    {'DATA_DIR': '/path/to/data', 'MANUAL_DATA_DIR': '/path/to/manual_data'}
    ```
    """
    result = {}
    i = 0
    while i < len(argv):
        arg = argv[i]
        # Handle --VAR=value format
        if arg.startswith("--") and "=" in arg and arg[2:].split("=")[0].isupper():
            var_name, value = arg[2:].split("=", 1)
            result[var_name] = value
        # Handle --VAR value format (where value is the next argument)
        elif arg.startswith("--") and arg[2:].isupper() and i + 1 < len(argv):
            var_name = arg[2:]
            value = argv[i + 1]
            # Only use this value if it doesn't look like another option
            if not value.startswith("--"):
                result[var_name] = value
                i += 1  # Skip the next argument since we used it as a value
        i += 1
    return result


cli_vars = find_all_caps_cli_vars()

########################################################
## Define defaults
########################################################
defaults = {}

# Absolute path to root directory of the project
if "BASE_DIR" in cli_vars:
    defaults["BASE_DIR"] = Path(cli_vars["BASE_DIR"])
else:
    defaults["BASE_DIR"] = Path(__file__).absolute().parent.parent


# OS type
def get_os():
    os_name = system()
    if os_name == "Windows":
        return "windows"
    elif os_name == "Darwin" or os_name == "Linux":
        return "nix"
    else:
        return "unknown"


if "OS_TYPE" in cli_vars:
    defaults["OS_TYPE"] = cli_vars["OS_TYPE"]
else:
    defaults["OS_TYPE"] = get_os()


## Current user
# dodo.py reads USER. POSIX shells export it, but Windows does not, so resolve
# it here rather than forcing every teammate to set USER in their own .env.
if "USER" in cli_vars:
    defaults["USER"] = cli_vars["USER"]
else:
    # getpass.getuser() checks LOGNAME, USER, LNAME and USERNAME in turn, so it
    # resolves on Windows (USERNAME) as well as POSIX shells (USER).
    defaults["USER"] = getpass.getuser()


## Stata executable
def get_stata_exe():
    """Get the name of the Stata executable based on the OS type."""
    if defaults["OS_TYPE"] == "windows":
        return "StataMP-64.exe"
    elif defaults["OS_TYPE"] == "nix":
        return "stata-mp"
    else:
        raise ValueError("Unknown OS type")


if "STATA_EXE" in cli_vars:
    defaults["STATA_EXE"] = cli_vars["STATA_EXE"]
else:
    defaults["STATA_EXE"] = get_stata_exe()

## Dates
# Committed constants that define the analysis window.
#
# These are deliberately NOT routed through config(), because config() resolves
# command-line arguments and environment variables ahead of the values set here.
# Two people with different .env files who build the same commit must produce
# identical output, so the analysis window is fixed in version control and
# changed only by editing this file.


# Full span the pipeline covers: the paper's sample plus the update window.
# Data pulls (CRSP, TAQ) use these; the replication exhibits subset to the
# paper window below.
START_DATE = datetime.strptime("2005-01-01", "%Y-%m-%d")
END_DATE = datetime.strptime("2025-12-31", "%Y-%m-%d")

# Replication subsample. Chinco, Clark-Joseph and Ye (2019), Section II.A:
# "every trading day from January 2005 to December 2012."
PAPER_START_DATE = datetime.strptime("2005-01-01", "%Y-%m-%d")
PAPER_END_DATE = datetime.strptime("2012-12-31", "%Y-%m-%d")

# The out-of-sample window we extend the paper with. Named explicitly rather
# than defined as "everything that is not the paper sample": the complement of
# a range is unbounded on both sides, so a stray 2004 or 2018 day would be
# pooled into what the exhibits label "the 2024 update window". That is the
# same silent pooling this split exists to prevent, one level down.
UPDATE_START_DATE = datetime.strptime("2024-01-01", "%Y-%m-%d")
UPDATE_END_DATE = datetime.strptime("2024-12-31", "%Y-%m-%d")

# The update window's days are listed, not drawn. `panel_dates` consumes one
# RNG sequentially across months, so a month's draw depends on how many months
# preceded it in the requested range: asking for 2024 alone and asking for
# 2005-2025 give different 2024 days. Deriving the update sample would
# therefore depend on exactly which bounds the caller passed, and the days
# already built do not reproduce under either call (November differs). Listing
# them makes the window reproducible by construction and keeps the panels we
# have. Add a day here and `doit minute_panel:update` will build it.
UPDATE_PANEL_DATES = [
    "2024-01-05", "2024-02-13", "2024-03-22", "2024-04-19",
    "2024-05-13", "2024-06-26", "2024-07-26", "2024-08-22",
    "2024-09-09", "2024-10-25", "2024-11-22", "2024-12-31",
]

# Which trading days the minute panel is built for. A LASSO per stock per
# minute over all 2,013 days of the paper's sample is a cluster job; "monthly"
# builds the first trading day of each month instead, which is 96 days and runs
# end to end on one machine in about an hour. Set to "all" for the full sample.
# This is a committed constant, not a .env setting, so that everyone building
# this commit produces the same panel.
PANEL_FREQUENCY = "monthly"

# Seed for choosing which day within each month "monthly" samples. Taking the
# *first* trading day of each month would sample only turn-of-the-month days,
# which carry a documented return, volume and flow anomaly; any result computed
# on such a subsample would inherit that bias. One random day per month,
# stratified so the sample still spans the whole period, avoids it. Committed
# so the draw is identical for everyone building this commit.
PANEL_SAMPLE_SEED = 20051203

# Which sampled days the LASSO tasks (doit lasso_day) cover. "demo" runs the first
# LASSO_DEMO_DAYS days, which takes minutes, so a plain `doit` from a clean clone
# stays cheap. "all" runs every sampled day: about 47 core-hours, meant for a
# cluster (see cluster/lasso_array.sbatch). Committed constants, not read from
# .env, like START_DATE and PANEL_FREQUENCY.
LASSO_DAYS = "demo"
LASSO_DEMO_DAYS = 3


## File paths
def if_relative_make_abs(path):
    """If a relative path is given, make it absolute, assuming
    that it is relative to the project root directory (BASE_DIR)

    Example
    -------
    ```
    >>> if_relative_make_abs(Path('_data'))
    WindowsPath('C:/Users/jdoe/GitRepositories/cookiecutter_chartbook/_data')

    >>> if_relative_make_abs(Path("C:/Users/jdoe/GitRepositories/cookiecutter_chartbook/_output"))
    WindowsPath('C:/Users/jdoe/GitRepositories/cookiecutter_chartbook/_output')
    ```
    """
    path = Path(path)
    if path.is_absolute():
        abs_path = path.resolve()
    else:
        abs_path = (defaults["BASE_DIR"] / path).resolve()
    return abs_path


defaults = {
    "DATA_DIR": if_relative_make_abs(Path("_data")),
    "MANUAL_DATA_DIR": if_relative_make_abs(Path("data_manual")),
    "OUTPUT_DIR": if_relative_make_abs(Path("_output")),
    # Credentials and contact details have no usable default, so they default
    # to empty, meaning "not set". Each lives in .env (see .env.example). The
    # pulls that need one check for it and stop with a message naming the
    # variable before any query runs; see `require_config` below.
    "WRDS_USERNAME": "",
    "SEC_USER_AGENT": "",
    **defaults,
}


def config(
    var_name,
    default=None,
    cast=None,
    settings_py_defaults=defaults,
    cli_vars=cli_vars,
    convert_dir_vars_to_abs_path=True,
):
    """Config defines a variable that can be used in the project. The definition of variables follows
    an order of precedence:
    1. Command line arguments
    2. Environment variables
    3. Settings.py file
    4. Defaults defined in-line in the local file
    5. Error
    """

    # 1. Command line arguments (highest priority)
    if var_name in cli_vars and cli_vars[var_name] is not None:
        value = cli_vars[var_name]
        # Apply cast if provided
        if cast is not None:
            value = cast(value)
        if "DIR" in var_name and convert_dir_vars_to_abs_path:
            value = if_relative_make_abs(Path(value))
        return value

    # 2. Environment variables through decouple
    # Use decouple but with a sentinel default to detect if it was found
    env_sentinel = object()
    env_value = _config(var_name, default=env_sentinel)
    if env_value is not env_sentinel:
        # Found in environment
        if cast is not None:
            env_value = cast(env_value)
        if "DIR" in var_name and convert_dir_vars_to_abs_path:
            env_value = if_relative_make_abs(Path(env_value))
        return env_value

    # 3. Settings.py defaults dictionary
    if var_name in defaults:
        default_value = defaults[var_name]
        # If default_value is directly usable (not a dict with metadata)
        if cast is not None:
            default_value = cast(default_value)
        return default_value

    # 4. Use the default value provided in the local file. Error if not found
    #
    # decouple treats `cast` as a callable and applies it unconditionally, so
    # forwarding cast=None raises "'NoneType' object is not callable" and turns
    # every `config(var, default=...)` call into an error regardless of the
    # default. Only forward `cast` when one was actually asked for.
    try:
        kwargs = {"default": default}
        if cast is not None:
            kwargs["cast"] = cast
        return _config(var_name, **kwargs)
    except Exception as e:
        raise ValueError(
            f"Configuration variable '{var_name}' is not defined. "
            f"Please set it via:\n"
            f"  1. Command line: --{var_name}=value\n"
            f"  2. Environment variable: export {var_name}=value\n"
            f"  3. .env file: {var_name}=value\n"
            f"Original error: {e}"
        ) from e


def require_config(var_name):
    """Return a setting that must be set, or raise naming the .env variable.

    For the credentials above, whose default is empty: passing an empty WRDS
    username to `wrds.Connection` makes it prompt for one, which would hang an
    unattended `doit` run instead of saying what is missing.
    """
    value = config(var_name)
    if not value:
        raise ValueError(f"{var_name} is not set. Add it to .env (see .env.example).")
    return value


def create_directories():
    config("DATA_DIR").mkdir(parents=True, exist_ok=True)
    config("OUTPUT_DIR").mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    create_directories()
