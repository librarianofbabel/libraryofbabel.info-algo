# Babel 5D

Explore a Babelia location as an ordered sequence of five-dimensional
integer points. This optional Python 3 example uses the decimal value of
the hidden location input from imagesearch.cpp. The generator is unchanged.

```sh
printf '123' > location.txt
python3 babel5d.py encode < location.txt > points.txt
python3 babel5d.py decode < points.txt > restored.txt
cmp location.txt restored.txt
python3 -m unittest
```

### Mapping

The 5D Geometry Research Brief proposes splitting 27 base-27 digits into
groups of 6, 6, 5, 5 and 5. The corresponding axis sizes multiply to
27^27. Repeated division with remainder from the last axis to the first
gives a unique point. Multiplication and addition in forward order undo
each division. The full grid needs 129 bits per point. An independent
binary orientation would require 130 bits. This example adds no such flag.

A Babelia location can be much larger than one point. Since
10^38 < 27^27 < 10^39, split decimal digits from the right into blocks
of 38. Write the most significant block first, one point per line.
For example, 123 maps to the single row `0 0 0 0 123`.
Restore all subsequent blocks with leading zeros to width 38. Reject
unused ranks and redundant leading zero blocks. This framing is specific
to this example. It avoids converting the entire location to an integer.
The output is a coordinate view and can occupy more space than the input.

### Why keep every coordinate?

The brief's parity example partitions the 32 binary vertices into two
disjoint sets of 16. For each axis, flipping just that bit pairs an even
vertex with an odd vertex. Dropping that axis therefore produces identical
four-dimensional counts for both sets, even when all five projections are
available. The test reproduces the collision and checks that the full
mixed-radix indices stay distinct. Preserve row order too. Swapping two
different blocks can change the location without changing any counts.
