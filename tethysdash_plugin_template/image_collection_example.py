from tethysapp.tethysdash.exceptions import VisualizationError
from tethysapp.tethysdash.plugin_helpers import TethysDashPlugin


class ImageCollectionExample(TethysDashPlugin):
    """Example of the ``imageCollection`` visualization: a grid of images.

    ``run()`` returns ``{"urls": [...], "title": str, "columns": int}``. The
    title and columns are optional; without ``columns`` the images wrap to fit
    the tile.
    """

    name = "image_collection_example"
    args = {"count": ["2", "4", "6", "9"], "columns": ["1", "2", "3"]}
    group = "Example"
    label = "Image Collection Example"
    type = "imageCollection"
    tags = ["example", "image", "collection"]
    description = "An example plugin for the image collection visualization"

    def run(self):
        """
        Return the image urls for the collection
        """
        # An arg bound to a variable input takes whatever value a viewer's
        # request sends, so keep it to the offered choices before using it.
        # Compared as text, since a number variable input sends a number.
        count, columns = str(self.count), str(self.columns)
        if count not in self.args["count"] or columns not in self.args["columns"]:
            raise VisualizationError("Unknown number of images or columns.")
        # picsum.photos returns a fixed image for each seed, so the example runs
        # without your own images.
        urls = [
            f"https://picsum.photos/seed/tethysdash-{index}/600/400"
            for index in range(int(count))
        ]

        return {"title": "Photo Collection", "urls": urls, "columns": int(columns)}
