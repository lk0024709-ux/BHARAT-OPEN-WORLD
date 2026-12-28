CXX ?= clang++
CXXFLAGS ?= -std=c++20 -O3 -Wall -Wextra

all: bharat_mesh_gen optimize_ragav optimize_2wheelers

bharat_mesh_gen: bharat_mesh_gen.cpp
	$(CXX) $(CXXFLAGS) -o bharat_mesh_gen bharat_mesh_gen.cpp

optimize_ragav: optimize_ragav.cpp
	$(CXX) $(CXXFLAGS) -o optimize_ragav optimize_ragav.cpp

optimize_2wheelers: optimize_2wheelers.cpp
	$(CXX) $(CXXFLAGS) -o optimize_2wheelers optimize_2wheelers.cpp

run: bharat_mesh_gen
	./bharat_mesh_gen ..

clean:
	rm -f bharat_mesh_gen optimize_ragav optimize_2wheelers
