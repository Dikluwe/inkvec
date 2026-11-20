# Inkvec pull request examples

Each case contains the opaque Lanczos PNG and the SVG from upstream and from the proposed patch. Run both builds with `inkvec input.png -o output.svg --mode quality --restore off --sr off`.

The input artwork is from [Lucide at `390e824`](https://github.com/lucide-icons/lucide/tree/390e824cfeaa6e3bbde491fc6473a3c0d1438d5a/icons). The examples add an opaque white background and rasterize the icons. The upstream license notice is included in [LUCIDE-LICENSE.txt](LUCIDE-LICENSE.txt).

The camera panel uses the final lossless-only guard. The Flower 2 and Git fork timings were measured on the preceding revision of the patch. The final guard preserved both of those SVGs byte for byte.
