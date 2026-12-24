"""Who the two people of the car are and how they are shown."""
from django.contrib.auth.models import Group, User

CAR_MEMBERS_GROUP = "car_members"


def car_members() -> list[User]:
    """The people of the car, always in the same order (by id)."""
    return list(User.objects.filter(groups__name=CAR_MEMBERS_GROUP).order_by("id"))


def is_car_member(user: User) -> bool:
    return user.groups.filter(name=CAR_MEMBERS_GROUP).exists()


def add_car_member(user: User) -> None:
    group, _ = Group.objects.get_or_create(name=CAR_MEMBERS_GROUP)
    group.user_set.add(user)


def display_name(user: User) -> str:
    return user.first_name or user.username


def user_ref(user: User) -> dict:
    """Compact representation used in every API payload."""
    return {"id": user.id, "name": display_name(user)}
