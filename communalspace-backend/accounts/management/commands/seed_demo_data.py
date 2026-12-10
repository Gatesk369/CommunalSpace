from announcements.models import Announcement
from businesses.models import Business, BusinessBranch, Follow
from communities.models import Community
from django.core.management.base import BaseCommand
from notifications.models import Notification
from posts.models import Comment, Like, Post

from accounts.models import User


class Command(BaseCommand):
    help = "Seeds the database with demo data for local development."

    def handle(self, *args, **options):
        community, _ = Community.objects.get_or_create(
            name="Kisaasi",
            defaults={"city": "Kampala", "address": "Kisaasi Trading Center"},
        )

        # Extra communities make the feed scope picker and community browsing
        # usable in local demos. get_or_create keeps this command safe to rerun.
        extra_community_seeds = [
            (
                "Kyanja",
                "Kampala",
                "Kyanja Road",
                "The potholes near Kyanja Market are getting bigger after the rain.",
                "Reminder: the Kyanja community clean-up is this Saturday morning.",
            ),
            (
                "Ntinda",
                "Kampala",
                "Ntinda Trading Center",
                "Does anyone know when the water supply on Ntinda Road will be restored?",
                "The new evening exercise group meets at Ntinda playground at 6pm.",
            ),
            (
                "Bukoto",
                "Kampala",
                "Bukoto Street",
                "A stray dog has been seen around Bukoto Street. Please keep an eye out.",
                "Thanks to everyone who helped clear the blocked drain yesterday.",
            ),
            (
                "Najjera",
                "Wakiso",
                "Najjera Trading Center",
                "The streetlight by Najjera Trading Center has been out for two nights.",
                "Does anyone have the contact for the local waste collection team?",
            ),
        ]
        for name, city, address, *_ in extra_community_seeds:
            Community.objects.get_or_create(
                name=name,
                defaults={"city": city, "address": address},
            )

        for name, _, _, *sample_posts in extra_community_seeds:
            extra_community = Community.objects.get(name=name)
            email_prefix = name.lower().replace(" ", "")
            extra_resident, _ = User.objects.get_or_create(
                email=f"{email_prefix}.resident@demo.com",
                defaults={
                    "first_name": name,
                    "last_name": "Resident",
                    "role": "resident",
                    "community": extra_community,
                    "is_active": True,
                },
            )
            extra_resident.set_password("demopass123")
            extra_resident.save()

            for content in sample_posts:
                Post.objects.get_or_create(
                    author=extra_resident,
                    community=extra_community,
                    post_type=Post.USER,
                    content=content,
                )

        admin_user, _ = User.objects.get_or_create(
            email="admin@demo.com",
            defaults={
                "first_name": "Rita",
                "last_name": "Nakato",
                "role": "community admin",
                "community": community,
                "is_active": True,
            },
        )
        admin_user.set_password("demopass123")
        admin_user.save()
        community.admins.add(admin_user)

        second_admin, _ = User.objects.get_or_create(
            email="admin2@demo.com",
            defaults={
                "first_name": "David",
                "last_name": "Okello",
                "role": "community admin",
                "community": community,
                "is_active": True,
            },
        )
        second_admin.set_password("demopass123")
        second_admin.save()
        community.admins.add(second_admin)

        resident, _ = User.objects.get_or_create(
            email="resident@demo.com",
            defaults={
                "first_name": "Amara",
                "last_name": "Muwonge",
                "role": "resident",
                "community": community,
                "is_active": True,
            },
        )
        resident.set_password("demopass123")
        resident.save()

        notification_recipient, recipient_created = User.objects.get_or_create(
            email="kamugisha.emma369@gmail.com",
            defaults={
                "first_name": "Emma",
                "last_name": "Kamugisha",
                "role": User.RESIDENT,
                "community": community,
                "is_active": True,
            },
        )
        if recipient_created:
            notification_recipient.set_password("demopass123")
            notification_recipient.save()

        owner, _ = User.objects.get_or_create(
            email="owner@demo.com",
            defaults={
                "first_name": "Sunrise",
                "last_name": "Bakery",
                "role": "business owner",
                "community": community,
                "is_active": True,
            },
        )
        owner.set_password("demopass123")
        owner.save()

        business, _ = Business.objects.get_or_create(
            name="Sunrise Bakery",
            defaults={
                "owner": owner,
                "community": community,
                "status": Business.APPROVED,
                "category": Business.FOOD_AND_DINING,
            },
        )

        BusinessBranch.objects.get_or_create(
            business=business,
            community=community,
            defaults={
                "address": "Kisaasi Main Road",
                "city": "Kampala",
                "contact_phone": "0700000000",
                "contact_email": "sunrise@demo.com",
                "status": BusinessBranch.APPROVED,
            },
        )

        for name in ["Kisaasi Hardware", "Heights Pharmacy"]:
            other_business, _ = Business.objects.get_or_create(
                name=name,
                defaults={
                    "owner": owner,
                    "community": community,
                    "status": Business.APPROVED,
                    "category": Business.RETAIL_AND_SHOPPING,
                },
            )
            BusinessBranch.objects.get_or_create(
                business=other_business,
                community=community,
                defaults={
                    "address": "Kisaasi Main Road",
                    "city": "Kampala",
                    "contact_phone": "0700000001",
                    "contact_email": f"{name.lower().replace(' ', '')}@demo.com",
                    "status": BusinessBranch.APPROVED,
                },
            )

        Follow.objects.get_or_create(follower=resident, business=business)

        Post.objects.get_or_create(
            author=resident,
            community=community,
            post_type=Post.USER,
            content="Anyone else notice the streetlight near the community hall is out again?",
        )

        Post.objects.get_or_create(
            author=owner,
            branch=business.branches.first(),
            community=community,
            post_type=Post.BUSINESS,
            content="Fresh batch of cardamom rolls just came out of the oven 🍞",
        )

        announcement, created = Announcement.objects.get_or_create(
            title="Power shut off this week",
            defaults={
                "content": "Power shut off this week from 8am-7pm across Kisaasi, Kyanja.",
                "urgency": Announcement.WARNING,
            },
        )
        if created:
            announcement.communities.add(community)

        # Engagement scenarios for Emma's account: an unread grouped like,
        # an unread comment, an already-read like, and non-navigable alerts.
        like_post, _ = Post.objects.get_or_create(
            author=notification_recipient,
            community=community,
            post_type=Post.USER,
            content="Has anyone seen the new notice board by the community hall?",
            defaults={"status": Post.ACTIVE},
        )
        comment_post, _ = Post.objects.get_or_create(
            author=notification_recipient,
            community=community,
            post_type=Post.USER,
            content="The walkway by the market could use better lighting.",
            defaults={"status": Post.ACTIVE},
        )
        read_post, _ = Post.objects.get_or_create(
            author=notification_recipient,
            community=community,
            post_type=Post.USER,
            content="I will be at the Kisaasi clean-up on Saturday.",
            defaults={"status": Post.ACTIVE},
        )

        like_actors = [resident, admin_user, owner]
        for actor in like_actors:
            Like.objects.get_or_create(user=actor, post=like_post)
        Notification.objects.update_or_create(
            recipient=notification_recipient,
            notification_type=Notification.LIKE,
            post=like_post,
            comment=None,
            defaults={
                "actor": like_actors[-1],
                "actor_count": len(like_actors),
                "message": "Sunrise and 2 others liked your post.",
                "is_read": False,
            },
        )

        comment_actors = [admin_user, owner, resident]
        for index in range(6):
            Comment.objects.get_or_create(
                author=comment_actors[index % len(comment_actors)],
                post=comment_post,
                parent=None,
                content=f"Earlier neighbor comment {index + 1}: this needs attention.",
            )
        target_comment, _ = Comment.objects.get_or_create(
            author=resident,
            post=comment_post,
            parent=None,
            content="I noticed that too. We should raise it at the next community meeting.",
        )
        Notification.objects.update_or_create(
            recipient=notification_recipient,
            notification_type=Notification.COMMENT,
            post=comment_post,
            comment=target_comment,
            defaults={
                "actor": resident,
                "message": 'Amara commented: "I noticed that too. We should raise it at the next community meeting."',
                "is_read": False,
            },
        )

        reply_post, _ = Post.objects.get_or_create(
            author=resident,
            community=community,
            post_type=Post.USER,
            content="Can we organize a safer route for school children?",
            defaults={"status": Post.ACTIVE},
        )
        parent_comment, _ = Comment.objects.get_or_create(
            author=notification_recipient,
            post=reply_post,
            parent=None,
            content="I can help coordinate with the nearby parents.",
        )
        reply_actors = [resident, admin_user, owner]
        for index in range(5):
            Comment.objects.get_or_create(
                author=reply_actors[index % len(reply_actors)],
                post=reply_post,
                parent=parent_comment,
                content=f"Thread reply {index + 1}: happy to help.",
            )
        target_reply, _ = Comment.objects.get_or_create(
            author=admin_user,
            post=reply_post,
            parent=parent_comment,
            content="I can bring this up with the community team tomorrow.",
        )
        Notification.objects.update_or_create(
            recipient=notification_recipient,
            notification_type=Notification.COMMENT,
            post=reply_post,
            comment=target_reply,
            defaults={
                "actor": admin_user,
                "message": 'Rita replied to your comment: "I can bring this up with the community team tomorrow."',
                "is_read": False,
            },
        )

        Like.objects.get_or_create(user=resident, post=read_post)
        Notification.objects.update_or_create(
            recipient=notification_recipient,
            notification_type=Notification.LIKE,
            post=read_post,
            comment=None,
            defaults={
                "actor": resident,
                "actor_count": 1,
                "message": "Amara liked your post.",
                "is_read": True,
            },
        )

        business, _ = Business.objects.get_or_create(
            name="Emma's Community Crafts",
            defaults={
                "owner": notification_recipient,
                "community": community,
                "status": Business.APPROVED,
                "category": Business.OTHER,
            },
        )
        Notification.objects.update_or_create(
            recipient=notification_recipient,
            notification_type=Notification.BUSINESS_APPROVAL,
            business=business,
            post=None,
            comment=None,
            defaults={
                "actor": admin_user,
                "message": "Your business Emma's Community Crafts has been approved.",
                "is_read": False,
            },
        )
        Notification.objects.update_or_create(
            recipient=notification_recipient,
            notification_type=Notification.ANNOUNCEMENT,
            announcement=announcement,
            post=None,
            comment=None,
            defaults={
                "actor": admin_user,
                "message": "New announcement: Power shut off this week.",
                "is_read": False,
            },
        )

        Post.objects.get_or_create(
            author=notification_recipient,
            community=community,
            post_type=Post.USER,
            content="Seed scenario: post removed by a moderator.",
            defaults={"status": Post.REMOVED},
        )

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))
        self.stdout.write("  Resident login: resident@demo.com / demopass123")
        self.stdout.write("  Business owner login: owner@demo.com / demopass123")
        self.stdout.write("  Community admin login: admin@demo.com / demopass123")
