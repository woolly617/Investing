CC := cc
CFLAGS := -Wall -Wextra -Werror -std=c11
BUILD_DIR := build
TARGET := $(BUILD_DIR)/investing
SRC := $(wildcard src/*.c)

$(TARGET): $(SRC) | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(SRC) -o $(TARGET)

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

.PHONY: clean

clean:
	rm -rf $(BUILD_DIR)
