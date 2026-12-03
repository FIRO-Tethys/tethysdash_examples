from tethysapp.tethysdash.plugin_helpers import TethysDashPlugin


class VariableInputExample(TethysDashPlugin):
    """Example of the ``variable_input`` visualization.

    A variable input is a dashboard control whose value other tiles use through
    ``${Variable Name}`` in their args. A plugin can supply one, with options it
    computes itself. ``run()`` returns:

    - ``variable_name``: the name other tiles refer to it by.
    - ``initial_value``: the value it starts with.
    - ``variable_options_source``: a list of options, plain values or
      ``{"label", "value"}`` dicts, for a dropdown; or the name of an input type,
      e.g. ``"text"``, ``"number"``, ``"checkbox"`` or ``"date"``.
    - ``show_label`` (optional): False hides the name above the input.
    """

    name = "variable_input_example"
    args = {}
    group = "Example"
    label = "Variable Input Example"
    type = "variable_input"
    tags = [
        "example",
        "variable input",
    ]
    description = "An example plugin for the variable input visualization"

    def run(self):
        """
        Return the variable input's name, starting value and options
        """
        layer_names = [
            {"label": "Observed River Stage", "value": 0},
            {"label": "River Stages 24 Hour Forecast", "value": 1},
        ]

        return {
            "variable_name": "Layer Name",
            # "" starts with nothing chosen; tiles using the variable wait for it.
            "initial_value": "",
            "variable_options_source": layer_names,
            "show_label": True,
        }
