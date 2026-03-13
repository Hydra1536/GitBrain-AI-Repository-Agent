from rest_framework import serializers
from .models import Repository, ChatSession, Message


class RepositorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Repository
        fields = "__all__"
        read_only_fields = ["user", "cloned_path", "indexed"]
        
class RepoSubmitSerializer(serializers.Serializer):
    github_url = serializers.URLField()
    

class ChatSessionSerializer(serializers.ModelSerializer):

    class Meta:
        model = ChatSession
        fields = "__all__"


class MessageSerializer(serializers.ModelSerializer):

    class Meta:
        model = Message
        fields = "__all__"