#!/usr/bin/env python3
"""btree_disk - Disk-oriented B-tree with page-based I/O simulation.

Usage: python btree_disk.py [--order N] [--demo]
"""
import sys, struct, json

class Page:
    def __init__(self, page_id, is_leaf=True):
        self.page_id = page_id
        self.is_leaf = is_leaf
        self.keys = []
        self.values = []    # Only for leaf nodes
        self.children = []  # Page IDs for internal nodes
        self.dirty = False

class DiskBTree:
    def __init__(self, order=4):
        self.order = order  # Max keys per node
        self.pages = {}
        self.next_page_id = 0
        self.io_reads = 0
        self.io_writes = 0
        self.root_id = self._alloc_page(is_leaf=True).page_id

    def _alloc_page(self, is_leaf=True):
        p = Page(self.next_page_id, is_leaf)
        self.next_page_id += 1
        self.pages[p.page_id] = p
        self.io_writes += 1
        return p

    def _read_page(self, page_id):
        self.io_reads += 1
        return self.pages[page_id]

    def _write_page(self, page):
        self.io_writes += 1
        page.dirty = False

    def search(self, key):
        return self._search(self.root_id, key)

    def _search(self, page_id, key):
        page = self._read_page(page_id)
        i = 0
        while i < len(page.keys) and key > page.keys[i]:
            i += 1
        if page.is_leaf:
            if i < len(page.keys) and key == page.keys[i]:
                return page.values[i]
            return None
        # Internal: if key == keys[i], go right child
        if i < len(page.keys) and key == page.keys[i]:
            return self._search(page.children[i+1], key)
        return self._search(page.children[i], key)

    def insert(self, key, value):
        root = self._read_page(self.root_id)
        if len(root.keys) == self.order:
            new_root = self._alloc_page(is_leaf=False)
            new_root.children = [self.root_id]
            self._split_child(new_root, 0)
            self.root_id = new_root.page_id
            self._write_page(new_root)
            self._insert_nonfull(new_root, key, value)
        else:
            self._insert_nonfull(root, key, value)

    def _insert_nonfull(self, page, key, value):
        i = len(page.keys) - 1
        if page.is_leaf:
            # Find position and insert
            while i >= 0 and key < page.keys[i]:
                i -= 1
            if i >= 0 and page.keys[i] == key:
                page.values[i] = value  # Update
            else:
                page.keys.insert(i+1, key)
                page.values.insert(i+1, value)
            self._write_page(page)
        else:
            while i >= 0 and key < page.keys[i]:
                i -= 1
            i += 1
            child = self._read_page(page.children[i])
            if len(child.keys) == self.order:
                self._split_child(page, i)
                if key > page.keys[i]:
                    i += 1
                child = self._read_page(page.children[i])
            self._insert_nonfull(child, key, value)

    def _split_child(self, parent, idx):
        child = self._read_page(parent.children[idx])
        mid = self.order // 2
        new_page = self._alloc_page(is_leaf=child.is_leaf)
        # Move upper half to new page
        parent.keys.insert(idx, child.keys[mid])
        if child.is_leaf:
            parent.values.insert(idx, child.values[mid]) if hasattr(parent, 'values') and parent.is_leaf else None
        parent.children.insert(idx+1, new_page.page_id)
        if child.is_leaf:
            # B+ tree: keep mid in left, copy up to parent
            new_page.keys = child.keys[mid:]
            new_page.values = child.values[mid:]
            child.keys = child.keys[:mid]
            child.values = child.values[:mid]
        else:
            new_page.keys = child.keys[mid+1:]
            child.keys = child.keys[:mid]
            new_page.children = child.children[mid+1:]
            child.children = child.children[:mid+1]
        self._write_page(child)
        self._write_page(new_page)
        self._write_page(parent)

    def range_scan(self, lo, hi):
        results = []
        self._range_scan(self.root_id, lo, hi, results)
        return results

    def _range_scan(self, page_id, lo, hi, results):
        page = self._read_page(page_id)
        if page.is_leaf:
            for k, v in zip(page.keys, page.values):
                if lo <= k <= hi:
                    results.append((k, v))
        else:
            for i, k in enumerate(page.keys):
                if lo <= k:
                    self._range_scan(page.children[i], lo, hi, results)
                if lo <= k <= hi and i+1 < len(page.children):
                    self._range_scan(page.children[i+1], lo, hi, results)
            if page.keys and hi > page.keys[-1]:
                self._range_scan(page.children[-1], lo, hi, results)

    def stats(self):
        def depth(pid, d=0):
            p = self.pages[pid]
            if p.is_leaf: return d
            return depth(p.children[0], d+1)
        return {
            "pages": len(self.pages),
            "depth": depth(self.root_id),
            "reads": self.io_reads,
            "writes": self.io_writes,
        }

def main():
    order = 4
    for i, a in enumerate(sys.argv[1:]):
        if a == "--order" and i+2 <= len(sys.argv[1:]): order = int(sys.argv[i+2])

    print(f"=== Disk B-Tree (order={order}) ===\n")
    bt = DiskBTree(order=order)

    # Insert
    import random
    keys = list(range(100))
    random.shuffle(keys)
    for k in keys:
        bt.insert(k, f"val_{k}")

    print(f"Inserted 100 keys")
    print(f"Stats: {bt.stats()}")

    # Point lookups
    bt.io_reads = bt.io_writes = 0
    for k in [0, 50, 99, 42]:
        v = bt.search(k)
        print(f"  search({k}) = {v}")
    print(f"  I/O for 4 lookups: {bt.io_reads} reads")

    # Range scan
    bt.io_reads = 0
    results = bt.range_scan(20, 30)
    print(f"\nRange [20,30]: {len(results)} results, {bt.io_reads} page reads")
    print(f"  Keys: {sorted(k for k,v in results)}")

    # Miss
    assert bt.search(999) is None
    print(f"\nsearch(999) = None ✓")

if __name__ == "__main__":
    main()
