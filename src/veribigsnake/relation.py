"""Class and functions for reasonning with restricted relations from a big snake expression."""

from dataclasses import dataclass

from .expression import Branch, BSExp, Fail, Prim, Seq, Skip, Star, Test
from .primitives import CMD_NEWSCENE


@dataclass(frozen=True)
class AddSceneRelation:
    scene: str
    priority: int


@dataclass(frozen=True)
class IdentityRelation:
    pass


Relation = AddSceneRelation | IdentityRelation


def sequence_relations(relLeft: Relation, relRight: Relation) -> Relation:
    match relLeft:
        case IdentityRelation():
            return relRight
        case AddSceneRelation(_, prioLeft):
            match relRight:
                case IdentityRelation():
                    return relLeft
                case AddSceneRelation(_, prioRight):
                    if prioRight > prioLeft:
                        return relRight
                    elif prioLeft > prioRight:
                        return relLeft
                    else:
                        return AddSceneRelation("CONFLICT", prioLeft)


def equal_relation(relA: Relation, relB: Relation) -> bool:
    return relA == relB


def relation_in_union(rel: Relation, union: list[Relation]) -> bool:
    return rel in union


def relational_semantic(e: BSExp) -> list["Relation"]:
    match e:
        case Skip():
            return [IdentityRelation()]
        case Fail():
            return []
        case Prim(name, args):
            if name == CMD_NEWSCENE:
                return [AddSceneRelation(args[0], int(args[1]))]
            else:
                return relational_semantic(Skip())
        case Test(_):
            return [IdentityRelation()]
        case Seq(items):
            leftSide = relational_semantic(items[0])
            rightSide = relational_semantic(items[1])
            unionResult = []
            for relLeft in leftSide:
                for relRight in rightSide:
                    sequencedRel = sequence_relations(relLeft, relRight)
                    if not relation_in_union(sequencedRel, unionResult):
                        unionResult.append(sequencedRel)
            return unionResult
        case Branch(items):
            leftSide = relational_semantic(items[0])
            rightSide = relational_semantic(items[1])
            for relLeft in leftSide:
                if not relation_in_union(relLeft, rightSide):
                    rightSide.append(relLeft)
            return rightSide
        case Star(_):
            raise TypeError(
                f"expression: {e!r} contains a star! That's not supposed to happen in a well formed big snake scene. Relation can not be computed."
            )
    raise TypeError(f"not an expression: {e!r}")


def get_scene(rel: Relation) -> str:
    match rel:
        case IdentityRelation():
            return ""
        case AddSceneRelation(scene, _):
            return scene


def rel_to_str(rel: Relation) -> str:
    match rel:
        case IdentityRelation():
            return "Identity"
        case AddSceneRelation(scene, prio):
            return "(" + scene + ", " + str(prio) + ")"
