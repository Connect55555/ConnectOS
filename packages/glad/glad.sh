# As in the book, without its tests: twelve of them open OpenGL windows, and
# there is no screen while building.
pip3 wheel -w dist --no-build-isolation --no-deps --no-cache-dir $PWD
pip3 install --no-index --find-links dist --no-user glad2
