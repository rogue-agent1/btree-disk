#!/usr/bin/env python3
"""B-tree — disk-oriented with page simulation."""
import sys

class BTreeNode:
    def __init__(self, leaf=True, order=4):
        self.keys = []
        self.values = []
        self.children = []
        self.leaf = leaf
        self.order = order

class BTree:
    def __init__(self, order=4):
        self.order = order
        self.root = BTreeNode(order=order)
        self.io_count = 0
    def search(self, key, node=None):
        node = node or self.root
        self.io_count += 1
        i = 0
        while i < len(node.keys) and key > node.keys[i]: i += 1
        if i < len(node.keys) and key == node.keys[i]:
            return node.values[i] if node.leaf else self.search(key, node.children[i+1])
        if node.leaf: return None
        return self.search(key, node.children[i])
    def insert(self, key, value):
        root = self.root
        if len(root.keys) == self.order - 1:
            new_root = BTreeNode(leaf=False, order=self.order)
            new_root.children.append(self.root)
            self._split(new_root, 0)
            self.root = new_root
        self._insert_nonfull(self.root, key, value)
    def _insert_nonfull(self, node, key, value):
        i = len(node.keys) - 1
        if node.leaf:
            while i >= 0 and key < node.keys[i]: i -= 1
            node.keys.insert(i+1, key)
            node.values.insert(i+1, value)
        else:
            while i >= 0 and key < node.keys[i]: i -= 1
            i += 1
            if len(node.children[i].keys) == self.order - 1:
                self._split(node, i)
                if key > node.keys[i]: i += 1
            self._insert_nonfull(node.children[i], key, value)
    def _split(self, parent, idx):
        order = self.order; child = parent.children[idx]
        mid = order // 2 - 1
        new = BTreeNode(leaf=child.leaf, order=order)
        parent.keys.insert(idx, child.keys[mid])
        if child.leaf: parent.values.insert(idx, child.values[mid])
        else: parent.values.insert(idx, None)
        new.keys = child.keys[mid+1:]
        new.values = child.values[mid+1:] if child.leaf else child.values[mid+1:]
        child.keys = child.keys[:mid]
        child.values = child.values[:mid] if child.leaf else child.values[:mid+1]
        if not child.leaf:
            new.children = child.children[mid+1:]
            child.children = child.children[:mid+1]
        parent.children.insert(idx+1, new)

if __name__ == "__main__":
    order = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    bt = BTree(order=order)
    for i in range(30):
        bt.insert(i, f"val-{i}")
    bt.io_count = 0
    for i in [0, 10, 20, 29, 99]:
        result = bt.search(i)
        print(f"  search({i}): {result} (IOs: {bt.io_count})")
        bt.io_count = 0
    print(f"\nB-tree order={order}, 30 keys inserted")
