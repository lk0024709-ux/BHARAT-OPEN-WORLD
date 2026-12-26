CXX ?= clang++
CXXFLAGS ?= -std=c++20 -O3 -Wall -Wextra

TARGET = bharat_mesh_gen

all: $(TARGET)

$(TARGET): bharat_mesh_gen.cpp
	$(CXX) $(CXXFLAGS) -o $(TARGET) bharat_mesh_gen.cpp

run: $(TARGET)
	./$(TARGET) ..

clean:
	rm -f $(TARGET)
