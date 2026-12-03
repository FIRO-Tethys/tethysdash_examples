from tethysapp.tethysdash.plugin_helpers import TethysDashPlugin


class TextExample(TethysDashPlugin):
    """Example of the ``text`` visualization.

    ``run()`` returns ``{"text": str}``. The text may be HTML; it is sanitized
    before it is shown, so scripts and event handlers are removed.
    """

    name = "text_example"
    args = {}
    group = "Example"
    label = "Text Example"
    type = "text"
    tags = [
        "example",
        "text",
    ]
    description = "An example plugin for the text visualization"

    def run(self):
        """
        Return the data for the text
        """

        return {"text": "<h3>Example</h3><p>Here is some <b>text</b>.</p>"}
