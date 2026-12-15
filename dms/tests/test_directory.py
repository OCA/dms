# Copyright 2017-2019 MuK IT GmbH.
# Copyright 2020 Creu Blanca
# Copyright 2021-2022 Tecnativa - Víctor Martínez
# Copyright 2024 Subteno - Timothée Vannier (https://www.subteno.com).
# Copyright 2026 Simone Rubino - PyTech
# License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
import base64
import os

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import new_test_user
from odoo.tests.common import tagged, users
from odoo.tools import mute_logger

from .common import StorageDatabaseBaseCase

_path = os.path.dirname(os.path.dirname(__file__))


class DirectoryTestCaseBase(StorageDatabaseBaseCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.subdirectory = cls.create_directory(directory=cls.directory)
        cls.file.directory_id = cls.subdirectory
        cls.new_storage = cls.create_storage(save_type="database")

    @users("dms-manager", "dms-user")
    def test_create_directory(self):
        root_directory = self.create_directory(storage=self.storage)
        sub_directory = self.create_directory(directory=root_directory)
        self.assertEqual(
            sub_directory.storage_id.id,
            self.storage.id,
            msg="The storage of the subdirectory should be the same as "
            "the root directory",
        )
        self.assertEqual(
            root_directory.count_directories,
            1,
            msg="The root directory should have one subdirectory",
        )

    @users("dms-manager", "dms-user")
    def test_copy_root_directory(self):
        copy_root_directory = self.directory.copy()
        copy_root_directory.flush_recordset()
        self.assertEqual(
            self.directory.storage_id.id,
            copy_root_directory.storage_id.id,
            msg="The storage of the copied root directory should be the same as the "
            "original root directory",
        )
        self.assertEqual(
            self.directory.count_directories,
            copy_root_directory.count_directories,
            msg="The copied root directory should have the same number of "
            "subdirectories as the original root directory",
        )
        self.assertEqual(
            self.directory.count_files,
            copy_root_directory.count_files,
            msg="The copied root directory should have the same number of "
            "files as the original root directory",
        )

    @users("dms-manager", "dms-user")
    def test_copy_sub_directory(self):
        copy_sub_directory = self.subdirectory.copy()
        self.assertEqual(
            self.subdirectory.storage_id.id,
            copy_sub_directory.storage_id.id,
            msg="The storage of the copied subdirectory should be the same as the "
            "original subdirectory",
        )
        self.assertEqual(
            self.subdirectory.count_directories,
            copy_sub_directory.count_directories,
            msg="The copied subdirectory should have the same number of subdirectories "
            "as the original subdirectory",
        )
        self.assertEqual(
            self.subdirectory.count_files,
            copy_sub_directory.count_files,
            msg="The copied subdirectory should have the same number of "
            "files as the original subdirectory",
        )

    @users("dms-manager", "dms-user")
    def test_copy_default_name(self):
        default_name = "Test Default Name"
        copied_directory = self.directory.copy(default={"name": default_name})
        self.assertEqual(default_name, copied_directory.name)
        # Cleanup for next user
        copied_directory.unlink()

    @users("dms-manager", "dms-user")
    def test_rename_directory(self):
        path_names = self.subdirectory.complete_name
        self.directory.write({"name": f"New Test Name {self.env.user.login}"})
        self.assertNotEqual(
            path_names,
            self.subdirectory.complete_name,
            msg="The path name of the subdirectory should have changed",
        )

    @users("dms-manager", "dms-user")
    def test_move_directory(self):
        with self.assertRaises(UserError, msg="The root directory should not be moved"):
            self.directory.write(
                {
                    "is_root_directory": False,
                    "parent_id": self.subdirectory.id,
                }
            )
        with self.assertRaises(
            UserError, msg="The subdirectory storage should not be changed"
        ):
            self.subdirectory.write(
                {
                    "is_root_directory": True,
                    "storage_id": self.new_storage.id,
                    "parent_id": False,
                }
            )
        self.subdirectory.write(
            {
                "is_root_directory": True,
                "storage_id": self.storage.id,
                "parent_id": False,
            }
        )
        new_directory = self.create_directory(storage=self.storage)
        self.subdirectory.write(
            {
                "is_root_directory": False,
                "storage_id": False,
                "parent_id": new_directory.id,
            }
        )
        with self.assertRaises(UserError, msg="The root directory should not be moved"):
            self.directory.storage_id = self.new_storage.id
            self.subdirectory.write(
                {
                    "is_root_directory": False,
                    "storage_id": False,
                    "parent_id": self.directory.id,
                }
            )

    @users("dms-manager", "dms-user")
    @mute_logger("odoo.models.unlink")
    def test_unlink_root_directory(self):
        root_directory = self.create_directory(storage=self.storage)
        sub_directory = self.create_directory(directory=root_directory)
        sub_files = self.create_file(directory=sub_directory)
        root_directory.unlink()
        self.assertFalse(
            sub_directory.exists(), msg="The subdirectory should not exist anymore"
        )
        self.assertFalse(
            sub_files.exists(), msg="The subfiles should not exist anymore"
        )

    @users("dms-manager", "dms-user")
    @mute_logger("odoo.models.unlink")
    def test_unlink_directory(self):
        root_directory = self.create_directory(storage=self.storage)
        sub_directory = self.create_directory(directory=root_directory)
        sub_files = self.create_file(directory=sub_directory)
        sub_directory.unlink()
        self.assertTrue(
            root_directory.exists(), msg="The root directory should still exist"
        )
        self.assertFalse(
            sub_files.exists(), msg="The subfiles should not exist anymore"
        )

    @users("dms-manager", "dms-user")
    def test_storage(self):
        root_directory = self.create_directory(storage=self.storage)
        sub_directory = self.create_directory(directory=root_directory)
        self.assertEqual(
            sub_directory.storage_id.id,
            self.storage.id,
            msg="The storage "
            "of the subdirectory should be the same as the root "
            "directory",
        )
        with self.assertRaises(
            UserError, msg="The storage of the root directory should " "not be changed"
        ):
            root_directory.write({"storage_id": self.new_storage.id})

    @users("dms-manager", "dms-user")
    def test_starred(self):
        self.directory.toggle_starred()
        self.subdirectory.write({"starred": True})
        starred = self.directory_model.search([("starred", "=", True)])
        self.assertIn(
            self.directory.id, starred.ids, msg="The directory should be starred"
        )
        self.assertIn(
            self.subdirectory.id, starred.ids, msg="The subdirectory should be starred"
        )

    @users("dms-manager", "dms-user")
    def test_count_directories(self):
        self.assertTrue(
            self.directory.count_directories,
            msg="The directory should have subdirectories",
        )

    @users("dms-manager", "dms-user")
    def test_count_files(self):
        self.assertTrue(
            self.subdirectory.count_files, msg="The subdirectory should have files"
        )

    @users("dms-manager", "dms-user")
    def test_count_elements(self):
        self.assertTrue(
            self.directory.count_elements,
            msg="The directory should have subdirectories and files",
        )

    @users("dms-manager", "dms-user")
    def test_count_total_directories(self):
        self.assertTrue(
            self.directory.count_total_directories,
            msg="The directory should have subdirectories",
        )

    @users("dms-manager", "dms-user")
    def test_count_count_total_files(self):
        self.assertTrue(
            self.directory.count_total_files, msg="The directory should have files"
        )

    @users("dms-manager", "dms-user")
    def test_count_total_elements(self):
        self.assertTrue(
            self.directory.count_total_elements,
            msg="The directory should have subdirectories and files",
        )

    @users("dms-manager", "dms-user")
    def test_code(self):
        self.directory.code = code = "TESTCODE"
        self.assertIn(code, self.directory.display_name)
        copied_directory = self.directory.copy()
        self.assertIn(code, copied_directory.code)
        # Cleanup for next user
        copied_directory.unlink()

    @users("dms-manager", "dms-user")
    def test_size(self):
        self.assertTrue(self.directory.size, msg="The directory should have a size")

    @users("dms-manager", "dms-user")
    def test_check_name_root_sub(self):
        """A sub-directory and a root directory can have the same name."""
        new_sub_directory = self.create_directory(directory=self.directory)
        generated_name = new_sub_directory.name
        new_root_directory = self.create_directory(storage=self.storage)
        new_root_directory.name = generated_name
        self.assertEqual(new_root_directory.name, new_sub_directory.name)

    @users("dms-manager", "dms-user")
    def test_check_name_different_code(self):
        """Sibling Directories with different code can have the same name."""
        sub_directory = self.create_directory(directory=self.directory)
        sub_directory.code = f"Code for User {self.env.uid}"
        other_sub_directory = self.create_directory(directory=self.directory)
        other_sub_directory.code = f"Other Code for User {self.env.uid}"
        other_sub_directory.name = sub_directory.name
        self.assertNotEqual(sub_directory.code, other_sub_directory.code)
        self.assertEqual(sub_directory.name, other_sub_directory.name)

    @users("dms-manager", "dms-user")
    def test_name_get(self):
        directory = self.subdirectory.with_context(dms_directory_show_path=True)
        self.assertTrue(
            "/" in directory.with_context(dms_directory_show_path=True).display_name,
            msg="The path should be displayed in the directory name",
        )

    @users("dms-manager", "dms-user")
    def test_name_search(self):
        directories = self.directory_model.name_search("/")
        self.assertTrue(len(directories), msg="The root directory should be found")

    @users("dms-manager", "dms-user")
    def test_search_panel(self):
        self.assertTrue(
            self.directory_model.search_panel_select_multi_range("parent_id"),
            msg="The parent_id field should be a multi range field",
        )
        self.assertTrue(
            self.directory_model.search_panel_select_multi_range("category_id"),
            msg="The category_id field should be a multi range field",
        )
        self.assertTrue(
            self.directory_model.search_panel_select_multi_range("tag_ids"),
            msg="The tag_ids field should be a multi range field",
        )

    def test_directory_unlink_custom(self):
        user = new_test_user(
            self.env, login="test-dms-customer-user", groups="dms.group_dms_user"
        )
        group = self.access_group_model.create(
            {"name": "Test read group", "explicit_user_ids": [Command.set(user.ids)]}
        )
        root_directory = self.create_directory(storage=self.storage)
        root_directory.group_ids = [Command.link(group.id)]
        with self.assertRaises(AccessError):
            root_directory.with_user(user).unlink()

    def test_user_no_permission(self):
        """When a user has no access to a directory,
        they can perform no CRUD."""
        user = self.user
        self.assertNotIn(user, self.directory.group_ids.users)
        directory = self.directory.with_user(user)
        self.assertFalse(directory.permission_create)
        self.assertFalse(directory.permission_read)
        self.assertFalse(directory.permission_unlink)
        self.assertFalse(directory.permission_write)

    def test_sudo_all_permission(self):
        """When a user is sudo, they can perform every CRUD."""
        directory = self.directory.sudo()
        self.assertTrue(directory.permission_create)
        self.assertTrue(directory.permission_read)
        self.assertTrue(directory.permission_unlink)
        self.assertTrue(directory.permission_write)

    def test_ensure_recursive_with_suffix(self):
        path = "level1/level2/level3/myfile.jpg"
        final_directory = self.directory_model.ensure_recursive(path, self.directory)
        self.assertEqual(final_directory.name, "level3")
        self.assertEqual(final_directory.parent_id.name, "level2")
        self.assertEqual(final_directory.parent_id.parent_id.name, "level1")
        self.assertEqual(final_directory.parent_id.parent_id.parent_id, self.directory)

    def test_ensure_recursive_with_root_slash(self):
        path = "/level1/level2/level3/"
        final_directory = self.directory_model.ensure_recursive(path, self.directory)
        self.assertEqual(final_directory.name, "level3")
        self.assertEqual(final_directory.parent_id.name, "level2")
        self.assertEqual(final_directory.parent_id.parent_id.name, "level1")
        self.assertEqual(final_directory.parent_id.parent_id.parent_id, self.directory)

    def test_ensure_recursive_just_file(self):
        path = "myfile.jpg"
        final_directory = self.directory_model.ensure_recursive(path, self.directory)
        self.assertEqual(final_directory, self.directory)

    def test_ensure_recursive_with_existing_directory(self):
        existing_directory = self.create_directory(
            storage=self.storage, directory=self.directory, name="level1"
        )
        path = "level1/level2/level3/"
        final_directory = self.directory_model.ensure_recursive(path, self.directory)
        self.assertEqual(final_directory.name, "level3")
        self.assertEqual(final_directory.parent_id.name, "level2")
        self.assertEqual(final_directory.parent_id.parent_id.name, "level1")
        self.assertEqual(final_directory.parent_id.parent_id, existing_directory)
        self.assertEqual(final_directory.parent_id.parent_id.parent_id, self.directory)

        # Check that calling ensure_recursive again does not create duplicate
        # directories.
        new_final_directory = self.directory_model.ensure_recursive(
            path, self.directory
        )
        self.assertEqual(new_final_directory, final_directory)
        self.assertEqual(new_final_directory.parent_id, final_directory.parent_id)
        self.assertEqual(new_final_directory.parent_id.parent_id, existing_directory)
        self.assertEqual(
            new_final_directory.parent_id.parent_id.parent_id, self.directory
        )


@tagged("post_install", "-at_install")
class DirectoryMailTestCase(StorageDatabaseBaseCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.params = cls.env["ir.config_parameter"].sudo()
        cls.params.set_param("mail.catchall.domain", "dmstest.com")
        cls.domain = cls.env["mail.alias.domain"].create({"name": "dmstest.com"})
        cls.alias = cls.env["mail.alias"].create(
            {
                "alias_model_id": cls.env["ir.model"]
                .search([("model", "=", "dms.directory")])
                .id,
                "alias_domain_id": cls.domain.id,
            }
        )

    @mute_logger("odoo.addons.mail.mail_thread")
    def test_mail_alias_files(self):
        self.directory.write({"alias_process": "files", "alias_name": "directory+test"})
        with open(os.path.join(_path, "tests", "data", "mail01.eml")) as file:
            self.env["mail.thread"].message_process(None, file.read())
        with open(os.path.join(_path, "tests", "data", "mail02.eml")) as file:
            self.env["mail.thread"].message_process(None, file.read())
        # Check file created from mail02.eml further, ensure we can decode b64 contents.
        dms_file = self.env["dms.file"].search([], limit=1, order="id desc")
        self.assertEqual(dms_file.name, "bookmarks-really-short.html")
        self.assertNotEqual(base64.b64decode(dms_file.content), dms_file.content)

    @mute_logger("odoo.addons.mail.mail_thread")
    def test_mail_alias_directory(self):
        self.directory.write(
            {"alias_process": "directory", "alias_name": "directory+test"}
        )
        self.assertEqual(
            self.directory.alias_id.display_name,
            f"{self.directory.alias_name}@{self.domain.name}",
        )
