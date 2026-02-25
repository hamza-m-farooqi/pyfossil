from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Optional

from .errors import KeyNotFoundError
from .storage import Storage, RECORD_HEADER_SIZE

NODE_HEADER_FORMAT = "<IQQQ"
NODE_HEADER_SIZE = struct.calcsize(NODE_HEADER_FORMAT)


@dataclass(frozen=True)
class ValueRef:
    address: int = 0
    referent: Optional[bytes] = None

    def get(self, storage: Storage) -> bytes:
        if self.referent is not None:
            return self.referent
        if self.address == 0:
            raise KeyNotFoundError("Value not set")
        return storage.read_record(self.address)

    def store(self, storage: Storage) -> "ValueRef":
        if self.address != 0:
            return self
        if self.referent is None:
            raise ValueError("No referent to store")
        address = storage.write_record(self.referent)
        return ValueRef(address=address)


@dataclass(frozen=True)
class Node:
    key: bytes
    value_ref: ValueRef
    left_ref: "NodeRef"
    right_ref: "NodeRef"


@dataclass(frozen=True)
class NodeRef:
    address: int = 0
    referent: Optional[Node] = None

    def get(self, storage: Storage) -> Optional[Node]:
        if self.referent is not None:
            return self.referent
        if self.address == 0:
            return None
        payload = storage.read_record(self.address)
        if len(payload) < NODE_HEADER_SIZE:
            raise ValueError("Node payload truncated")
        key_len, value_addr, left_addr, right_addr = struct.unpack(
            NODE_HEADER_FORMAT, payload[:NODE_HEADER_SIZE]
        )
        key = payload[NODE_HEADER_SIZE : NODE_HEADER_SIZE + key_len]
        if len(key) != key_len:
            raise ValueError("Node key truncated")
        return Node(
            key=key,
            value_ref=ValueRef(address=value_addr),
            left_ref=NodeRef(address=left_addr),
            right_ref=NodeRef(address=right_addr),
        )

    def store(self, storage: Storage) -> "NodeRef":
        if self.address != 0:
            return self
        if self.referent is None:
            return self
        value_ref = self.referent.value_ref.store(storage)
        left_ref = self.referent.left_ref.store(storage)
        right_ref = self.referent.right_ref.store(storage)
        payload = struct.pack(
            NODE_HEADER_FORMAT,
            len(self.referent.key),
            value_ref.address,
            left_ref.address,
            right_ref.address,
        ) + self.referent.key
        address = storage.write_record(payload)
        return NodeRef(address=address)


class ImmutableBSTEngine:
    def __init__(self, storage: Storage):
        self._storage = storage
        self._root_ref = NodeRef(address=self._storage.get_root_address())

    def _refresh_root(self) -> None:
        self._root_ref = NodeRef(address=self._storage.get_root_address())

    def get(self, key: bytes) -> bytes:
        node = self._root_ref.get(self._storage)
        while node is not None:
            if key < node.key:
                node = node.left_ref.get(self._storage)
            elif node.key < key:
                node = node.right_ref.get(self._storage)
            else:
                return node.value_ref.get(self._storage)
        raise KeyNotFoundError(key)

    def set(self, key: bytes, value: bytes) -> None:
        if self._storage.lock():
            self._refresh_root()
        value_ref = ValueRef(referent=value)
        self._root_ref = self._insert(self._root_ref, key, value_ref)

    def delete(self, key: bytes) -> None:
        if self._storage.lock():
            self._refresh_root()
        self._root_ref = self._delete(self._root_ref, key)

    def commit(self) -> None:
        self._root_ref = self._root_ref.store(self._storage)
        self._storage.commit_root_address(self._root_ref.address)

    def close(self) -> None:
        self._storage.close()

    def compact_into(self, new_storage: Storage) -> NodeRef:
        root = self._clone_ref(self._root_ref)
        return root.store(new_storage)

    def live_bytes(self) -> int:
        return self._live_bytes(self._root_ref)

    def _insert(self, node_ref: NodeRef, key: bytes, value_ref: ValueRef) -> NodeRef:
        node = node_ref.get(self._storage)
        if node is None:
            return NodeRef(
                referent=Node(
                    key=key,
                    value_ref=value_ref,
                    left_ref=NodeRef(),
                    right_ref=NodeRef(),
                )
            )
        if key < node.key:
            return NodeRef(
                referent=Node(
                    key=node.key,
                    value_ref=node.value_ref,
                    left_ref=self._insert(node.left_ref, key, value_ref),
                    right_ref=node.right_ref,
                )
            )
        if node.key < key:
            return NodeRef(
                referent=Node(
                    key=node.key,
                    value_ref=node.value_ref,
                    left_ref=node.left_ref,
                    right_ref=self._insert(node.right_ref, key, value_ref),
                )
            )
        return NodeRef(
            referent=Node(
                key=key,
                value_ref=value_ref,
                left_ref=node.left_ref,
                right_ref=node.right_ref,
            )
        )

    def _delete(self, node_ref: NodeRef, key: bytes) -> NodeRef:
        node = node_ref.get(self._storage)
        if node is None:
            raise KeyNotFoundError(key)
        if key < node.key:
            return NodeRef(
                referent=Node(
                    key=node.key,
                    value_ref=node.value_ref,
                    left_ref=self._delete(node.left_ref, key),
                    right_ref=node.right_ref,
                )
            )
        if node.key < key:
            return NodeRef(
                referent=Node(
                    key=node.key,
                    value_ref=node.value_ref,
                    left_ref=node.left_ref,
                    right_ref=self._delete(node.right_ref, key),
                )
            )
        if node.left_ref.address == 0 and node.left_ref.referent is None:
            return node.right_ref
        if node.right_ref.address == 0 and node.right_ref.referent is None:
            return node.left_ref
        successor = self._min_node(node.right_ref)
        return NodeRef(
            referent=Node(
                key=successor.key,
                value_ref=successor.value_ref,
                left_ref=node.left_ref,
                right_ref=self._delete(node.right_ref, successor.key),
            )
        )

    def _min_node(self, node_ref: NodeRef) -> Node:
        node = node_ref.get(self._storage)
        if node is None:
            raise KeyNotFoundError("Empty subtree")
        while True:
            left = node.left_ref.get(self._storage)
            if left is None:
                return node
            node = left

    def _clone_ref(self, node_ref: NodeRef) -> NodeRef:
        node = node_ref.get(self._storage)
        if node is None:
            return NodeRef()
        value = node.value_ref.get(self._storage)
        return NodeRef(
            referent=Node(
                key=node.key,
                value_ref=ValueRef(referent=value),
                left_ref=self._clone_ref(node.left_ref),
                right_ref=self._clone_ref(node.right_ref),
            )
        )

    def _live_bytes(self, node_ref: NodeRef) -> int:
        node = node_ref.get(self._storage)
        if node is None:
            return 0
        value = node.value_ref.get(self._storage)
        value_payload = len(value)
        node_payload = NODE_HEADER_SIZE + len(node.key)
        total = (RECORD_HEADER_SIZE + value_payload) + (RECORD_HEADER_SIZE + node_payload)
        total += self._live_bytes(node.left_ref)
        total += self._live_bytes(node.right_ref)
        return total
