from datetime import datetime

from tethysapp.tethysdash.plugin_helpers import TethysDashPlugin


class ArgTypesExample(TethysDashPlugin):
    """The kinds of arg a plugin declares, and what each looks like in Python.

    ``args`` maps each arg's name to its type, which decides the input the
    dashboard editor shows for it. Arg names become attributes of the plugin
    (``self.count``), and ``get_arg(name, default)`` reads them too. Any arg can
    also be bound to a dashboard variable input by giving it the value
    ``${Variable Name}``, except a secret arg.

    The table this returns lists each arg's value and Python type, so adding it
    to a dashboard shows exactly what a plugin receives.
    """

    name = "arg_types_example"
    group = "Example"
    label = "Arg Types Example"
    type = "table"
    tags = ["example", "args", "table"]
    description = "Shows the value and Python type each kind of plugin arg arrives as"
    args = {
        # A text box. Arrives as a string.
        "title_text": "text",
        # A number box. Arrives as a string when typed into the editor, and as a
        # number when bound to a number variable input, so convert it.
        "count": "number",
        # A True/False choice. Arrives as a bool.
        "show_details": "checkbox",
        # A date picker. TethysDash parses it into a datetime before run(),
        # except the "Latest" preset, which arrives as the string "latest" for
        # the plugin to resolve (e.g. to its newest available data).
        "as_of": "date",
        # A dropdown of strings. Arrives as the chosen string.
        "color": ["red", "green", "blue"],
        # A dropdown whose options show a label but send a value.
        "station": [
            {"label": "Salt Lake City", "value": "SLC"},
            {"label": "Denver", "value": "DEN"},
        ],
        # A dropdown whose options bring their own args ("sub_args"), shown once
        # the option is chosen. Each sub-arg arrives under "<arg>.<sub-arg>":
        # read it with get_arg("location.latitude"). Sub-args of an option chosen
        # earlier can still arrive, so read those of the chosen option only.
        "location": [
            {
                "label": "Coordinates",
                "value": "coordinates",
                "sub_args": {"latitude": "number", "longitude": "number"},
            },
            {
                "label": "Gauge",
                "value": "gauge",
                "sub_args": {"gauge_id": "text"},
            },
        ],
        # Listed in optional_args below: it may be left empty.
        "note": "text",
        # A credential the author enters once. It is stored encrypted, never
        # saved in the dashboard or sent back to the browser, and arrives as a
        # plain string. Never return it or put it in a message or an error.
        "api_key": "secret",
    }
    # Args that may be left empty. An empty optional arg is None, and the tile
    # runs without waiting for it. Secret args cannot be optional.
    optional_args = ("note",)

    def run(self):
        """
        Return a table of every arg's value and type
        """
        rows = [
            _row("title_text", self.title_text),
            _row("count", self.count, _describe_number(self.count)),
            _row("show_details", self.show_details),
            _row("as_of", self.as_of, _describe_date(self.as_of)),
            _row("color", self.color),
            _row("station", self.station),
            _row("location", self.location),
        ]
        # The chosen option's sub-args, as declared in args, read by their full
        # names.
        declared = {
            option["value"]: option.get("sub_args", {})
            for option in self.args["location"]
        }
        for sub_arg in declared.get(self.location, {}):
            name = f"location.{sub_arg}"
            rows.append(_row(name, self.get_arg(name)))
        rows.append(
            _row("note", self.note, "left empty" if self.note is None else "")
        )
        # Describe the secret without showing anything of it, not even its
        # length: a result holding a secret's value is refused rather than sent.
        rows.append(
            {
                "arg": "api_key",
                # TethysDash never runs a plugin whose secret has not been set.
                "value": "set",
                "python type": type(self.api_key).__name__,
                "notes": "secret values are never shown",
            }
        )

        return {
            "title": "Plugin Args",
            "subtitle": "What each arg type arrives as in Python",
            "data": rows,
        }


def _row(name, value, notes=""):
    return {
        "arg": name,
        "value": str(value),
        "python type": type(value).__name__,
        "notes": notes,
    }


def _describe_number(value):
    try:
        return f"as a number: {float(value)}"
    except (TypeError, ValueError):
        return "not a number"


def _describe_date(value):
    if value == "latest":
        return 'the "Latest" preset, for the plugin to resolve'
    if isinstance(value, datetime):
        return f"ISO: {value.isoformat()}"
    return ""
