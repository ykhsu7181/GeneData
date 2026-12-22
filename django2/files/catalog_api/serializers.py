from django.contrib.auth import get_user_model
from django.core.validators import RegexValidator
from rest_framework import serializers

from files.models import ContextEntity, CoreAuditEvent, DataAsset, Project, ProjectMembership


project_code_validator = RegexValidator(
    regex=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
    message="Use letters, numbers, dot, underscore, or hyphen.",
)


class SessionLoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150, trim_whitespace=True)
    password = serializers.CharField(max_length=4096, trim_whitespace=False, write_only=True)


class PaginationSerializer(serializers.Serializer):
    limit = serializers.IntegerField(required=False, default=50, min_value=1, max_value=200)
    offset = serializers.IntegerField(required=False, default=0, min_value=0)


class StrictInputSerializer(serializers.Serializer):
    """Reject unapproved API input instead of silently discarding it."""

    def to_internal_value(self, data):
        if not hasattr(data, "keys"):
            raise serializers.ValidationError({"non_field_errors": ["Expected an object."]})
        unknown = set(data.keys()) - set(self.fields)
        if unknown:
            raise serializers.ValidationError({
                key: ["Unknown field."] for key in sorted(unknown)
            })
        return super().to_internal_value(data)


class DataAssetListFilterSerializer(StrictInputSerializer):
    q = serializers.CharField(required=False, default="", max_length=255)
    asset_code = serializers.CharField(required=False, default="", max_length=100)
    project_code = serializers.CharField(required=False, default="", max_length=100)
    data_type_key = serializers.CharField(required=False, default="", max_length=100)
    profile_key = serializers.CharField(required=False, default="", max_length=100)
    status = serializers.ChoiceField(
        required=False, default="", choices=[("", "All"), *DataAsset.STATUS_CHOICES]
    )
    visibility = serializers.ChoiceField(
        required=False, default="", choices=[("", "All"), *DataAsset.VISIBILITY_CHOICES]
    )
    context_code = serializers.CharField(required=False, default="", max_length=100)
    namespace_key = serializers.CharField(required=False, default="", max_length=100)
    external_value = serializers.CharField(required=False, default="", max_length=255)
    limit = serializers.IntegerField(required=False, default=50, min_value=1, max_value=200)
    offset = serializers.IntegerField(required=False, default=0, min_value=0)

    def validate(self, attrs):
        if bool(attrs["namespace_key"]) != bool(attrs["external_value"]):
            raise serializers.ValidationError(
                "namespace_key and external_value must be supplied together."
            )
        return attrs


class ReviewQueueFilterSerializer(StrictInputSerializer):
    project_code = serializers.CharField(required=False, default="", max_length=100)
    status = serializers.ChoiceField(required=False, default="", choices=(
        ("", "All"),
        (DataAsset.STATUS_SUBMITTED, "Submitted"),
        (DataAsset.STATUS_APPROVED, "Approved"),
    ))
    data_type_key = serializers.CharField(required=False, default="", max_length=100)
    limit = serializers.IntegerField(required=False, default=50, min_value=1, max_value=200)
    offset = serializers.IntegerField(required=False, default=0, min_value=0)


class DataAssetContextLinkInputSerializer(StrictInputSerializer):
    context_code = serializers.CharField(max_length=100)
    relation_type = serializers.CharField(max_length=100)
    position = serializers.IntegerField(required=False, default=0, min_value=0)


class DataAssetRelationInputSerializer(StrictInputSerializer):
    target_asset_code = serializers.CharField(max_length=100)
    relation_type = serializers.CharField(max_length=100)


class DataAssetDraftUpdateSerializer(StrictInputSerializer):
    content_digest = serializers.RegexField(regex=r"^[0-9a-f]{64}$")
    name = serializers.CharField(required=False, allow_blank=True, max_length=255)
    version = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=100
    )
    description = serializers.CharField(required=False, allow_blank=True)
    visibility = serializers.ChoiceField(
        required=False, choices=DataAsset.VISIBILITY_CHOICES
    )
    metadata = serializers.JSONField(required=False)
    context_links = DataAssetContextLinkInputSerializer(required=False, many=True)
    asset_relations = DataAssetRelationInputSerializer(required=False, many=True)

    def validate(self, attrs):
        if set(attrs) == {"content_digest"}:
            raise serializers.ValidationError("At least one draft field is required.")
        return attrs


class DataAssetTransitionSerializer(StrictInputSerializer):
    action = serializers.ChoiceField(choices=(
        "submit", "return", "approve", "withdraw_approval", "release", "archive"
    ))
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class ContextListFilterSerializer(StrictInputSerializer):
    project_code = serializers.CharField(max_length=100)
    context_type_key = serializers.CharField(required=False, default="", max_length=100)
    profile_key = serializers.CharField(required=False, default="", max_length=100)
    context_code = serializers.CharField(required=False, default="", max_length=100)
    status = serializers.ChoiceField(
        required=False, default="", choices=[("", "All"), *ContextEntity.STATUS_CHOICES]
    )
    limit = serializers.IntegerField(required=False, default=50, min_value=1, max_value=200)
    offset = serializers.IntegerField(required=False, default=0, min_value=0)


class ContextRelationInputSerializer(StrictInputSerializer):
    target_context_code = serializers.CharField(max_length=100)
    relation_type = serializers.CharField(max_length=100)


class ContextDraftUpdateSerializer(StrictInputSerializer):
    content_digest = serializers.RegexField(regex=r"^[0-9a-f]{64}$")
    name = serializers.CharField(required=False, allow_blank=True, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    metadata = serializers.JSONField(required=False)
    relations = ContextRelationInputSerializer(required=False, many=True)

    def validate(self, attrs):
        if set(attrs) == {"content_digest"}:
            raise serializers.ValidationError("At least one draft field is required.")
        return attrs


class ContextTransitionSerializer(StrictInputSerializer):
    action = serializers.ChoiceField(choices=("activate", "archive"))
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class ExternalIdentifierCreateSerializer(StrictInputSerializer):
    namespace_key = serializers.CharField(max_length=100)
    value = serializers.CharField(max_length=255)


class ExternalIdentifierDeleteSerializer(StrictInputSerializer):
    pass


class AssetProfileFilterSerializer(serializers.Serializer):
    data_type_key = serializers.CharField(required=False, default="", max_length=100)
    profile_key = serializers.CharField(required=False, default="", max_length=100)

    def validate(self, attrs):
        if bool(attrs["data_type_key"]) != bool(attrs["profile_key"]):
            raise serializers.ValidationError(
                "data_type_key and profile_key must be supplied together."
            )
        return attrs


class ContextProfileFilterSerializer(serializers.Serializer):
    context_type_key = serializers.CharField(required=False, default="", max_length=100)
    profile_key = serializers.CharField(required=False, default="", max_length=100)

    def validate(self, attrs):
        if bool(attrs["context_type_key"]) != bool(attrs["profile_key"]):
            raise serializers.ValidationError(
                "context_type_key and profile_key must be supplied together."
            )
        return attrs


class ProjectCreateSerializer(serializers.Serializer):
    project_code = serializers.CharField(
        max_length=100, validators=[project_code_validator]
    )
    project_name = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=255
    )
    description = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class ProjectMemberAddSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    role = serializers.ChoiceField(choices=ProjectMembership.ROLE_CHOICES)
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class ProjectMemberRoleSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=ProjectMembership.ROLE_CHOICES)
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class ProjectMemberDeleteSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class ProjectAuditFilterSerializer(PaginationSerializer):
    asset_code = serializers.CharField(required=False, default="", max_length=100)
    context_code = serializers.CharField(required=False, default="", max_length=100)
    event_type = serializers.ChoiceField(
        required=False,
        default="",
        choices=[("", "All"), *CoreAuditEvent.EVENT_TYPE_CHOICES],
    )


class ProjectOutputSerializer(serializers.ModelSerializer):
    current_user_role = serializers.CharField(read_only=True)

    class Meta:
        model = Project
        fields = (
            "project_code",
            "project_name",
            "status",
            "description",
            "current_user_role",
            "created_at",
            "updated_at",
        )


class ProjectMembershipOutputSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    display_name = serializers.SerializerMethodField()

    class Meta:
        model = ProjectMembership
        fields = (
            "user_id",
            "username",
            "display_name",
            "role",
            "created_at",
            "updated_at",
        )

    def get_display_name(self, membership):
        return membership.user.get_full_name() or membership.user.get_username()


class CoreAuditEventOutputSerializer(serializers.ModelSerializer):
    event_id = serializers.IntegerField(source="id", read_only=True)
    actor = serializers.CharField(source="actor.username", read_only=True)
    asset_code = serializers.SerializerMethodField()
    context_code = serializers.SerializerMethodField()
    subject_user = serializers.SerializerMethodField()

    class Meta:
        model = CoreAuditEvent
        fields = (
            "event_id",
            "event_type",
            "actor",
            "asset_code",
            "context_code",
            "subject_user",
            "from_value",
            "to_value",
            "reason",
            "created_at",
        )

    def get_asset_code(self, event):
        return event.asset.asset_code if event.asset_id else None

    def get_context_code(self, event):
        return event.context.context_code if event.context_id else None

    def get_subject_user(self, event):
        return event.subject_user.username if event.subject_user_id else None


def user_by_exact_username(username):
    user = get_user_model().objects.filter(username=username, is_active=True).first()
    if user is None or user.get_username() != username:
        return None
    return user


def project_profile(profile):
    return {
        "data_type_key": profile.data_type_key,
        "profile_key": profile.profile_key,
        "profile_family": profile.profile_family,
        "schema_version": profile.schema_version,
        "metadata_schema": profile.metadata_schema,
        "public_metadata_fields": list(profile.public_metadata_fields),
        "file_roles": {
            key: {
                "class": rule.role_class,
                "minimum": rule.minimum,
                "maximum": rule.maximum,
            }
            for key, rule in sorted(profile.file_role_rules.items())
        },
        "context_rules": _project_cardinality_rules(profile.context_link_rules),
        "asset_relation_rules": _project_cardinality_rules(profile.outgoing_relations),
    }


def project_context_profile(profile):
    return {
        "context_type_key": profile.context_type_key,
        "profile_key": profile.profile_key,
        "profile_family": profile.profile_family,
        "schema_version": profile.schema_version,
        "metadata_schema": profile.metadata_schema,
        "public_metadata_fields": list(profile.public_metadata_fields),
        "relation_rules": _project_cardinality_rules(profile.outgoing_relations),
    }


def project_namespace(namespace):
    return {
        "key": namespace.key,
        "display_name": namespace.name,
        "value_hint": namespace.pattern,
        "allowed_targets": list(namespace.allowed_target_kinds),
        "resolver_template": namespace.resolver_url_template,
        "deprecated": namespace.deprecated,
    }


def project_relation(relation):
    return {
        "key": relation.key,
        "display_name": relation.key.replace("_", " "),
        "source_kind": relation.source_kind,
        "target_kind": relation.target_kind,
        "direction": "directed" if relation.directed else "undirected",
        "description": "",
    }


def _project_cardinality_rules(rules):
    return {
        key: {
            "minimum": rule.minimum,
            "maximum": rule.maximum,
            "allowed_target_profiles": list(rule.allowed_target_profiles),
        }
        for key, rule in sorted(rules.items())
    }
