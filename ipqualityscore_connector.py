# This source file is ipqualityscore_connector.py.
#
# Copyright (c) 2021-2026 IPQualityScore.com
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software distributed under
# the License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND,
# either express or implied. See the License for the specific language governing permissions
# and limitations under the License.

import re
import urllib.parse

# Phantom imports
import phantom.app as phantom
import requests

# Global imports
import simplejson as json
from phantom.action_result import ActionResult
from phantom.base_connector import BaseConnector

# Local imports
import ipqualityscore_consts as consts


class IpqualityscoreConnector(BaseConnector):
    def __init__(self):
        super().__init__()

    def handle_action(self, param):
        result = None
        action_id = self.get_action_identifier()
        if action_id == consts.ACTION_ID_URL_CHECKER:
            result = self.check_url(param)
        elif action_id == consts.ACTION_ID_IP_REPUTATION:
            result = self.ip_reputation(param)
        elif action_id == consts.ACTION_ID_EMAIL_VALIDATION:
            result = self.email_validation(param)
        elif action_id == consts.ACTION_ID_PHONE_VALIDATION:
            result = self.phone_validation(param)
        elif action_id == consts.ACTION_ID_DARK_WEB_LEAK:
            result = self.darkwebleak(param)
        elif action_id == phantom.ACTION_ID_TEST_ASSET_CONNECTIVITY:
            result = self.test_asset_connectivity()

        return result

    def _get_error_message_from_exception(self, e):
        """This method is used to get appropriate error messages from the exception.
        :param e: Exception object
        :return: error message
        """
        error_code = None
        error_message = consts.ERROR_MESSAGE_UNAVAILABLE
        self.error_print("Error occurred.", e)

        try:
            if e.args:
                if len(e.args) > 1:
                    error_code = e.args[0]
                    error_message = e.args[1]
                elif len(e.args) == 1:
                    error_code = consts.ERROR_CODE_MESSAGE
                    error_message = e.args[0]
            else:
                error_code = consts.ERROR_CODE_MESSAGE
        except BaseException:
            error_code = consts.ERROR_CODE_MESSAGE

        try:
            if error_code in consts.ERROR_CODE_MESSAGE:
                error_text = f"Error Message: {error_message}"
            else:
                error_text = f"Error Code: {error_code}. Error Message: {error_message}"
        except BaseException:
            self.debug_print(consts.PARSE_ERROR_MESSAGE)
            error_text = consts.PARSE_ERROR_MESSAGE

        return error_text

    def _validate_integer(self, action_result, parameter, key):
        if parameter is not None:
            try:
                if not float(parameter).is_integer():
                    return (
                        action_result.set_status(
                            phantom.APP_ERROR, consts.VALID_INTEGER_MESSAGE.format(key)
                        ),
                        None,
                    )

                parameter = int(parameter)
            except BaseException:
                return (
                    action_result.set_status(
                        phantom.APP_ERROR, consts.VALID_INTEGER_MESSAGE.format(key)
                    ),
                    None,
                )

            if parameter < 0:
                return (
                    action_result.set_status(
                        phantom.APP_ERROR, consts.NON_NEGATIVE_INTEGER_MESSAGE.format(key)
                    ),
                    None,
                )

        return phantom.APP_SUCCESS, parameter

    def _validate_email(self, action_result, parameter):
        if parameter is not None:
            if not re.fullmatch(consts.EMAIL_REG, str(parameter)):
                return (
                    action_result.set_status(phantom.APP_ERROR, consts.EMAIL_FORMAT_ERROR_MESSAGE),
                    None,
                )
        return phantom.APP_SUCCESS, parameter

    def test_asset_connectivity(self):
        self.save_progress(consts.IPQUALITYSCORE_MESSAGE_CONNECTIVITY)
        try:
            # nosemgrep: python.requests.best-practice.use-timeout.use-timeout  # noqa: ERA001
            response = requests.get(
                consts.IPQUALITYSCORE_API_TEST, headers=self._get_auth_headers()
            )
            # python.requests.best-practice.use-timeout.use-timeout
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"test_asset_connectivity: {err}")
            err_message = f"{consts.IPQUALITYSCORE_ERROR_CONNECTIVITY_TEST}. {consts.IPQUALITYSCORE_MESSAGE_CHECK_CONNECTIVITY}. Error Occurred: {err}"
            return self.set_status(phantom.APP_ERROR, err_message)

        if response.status_code == 509:
            self.save_progress(consts.IPQUALITYSCORE_SERVER_ERROR_RATE_LIMIT)
            self.save_progress(consts.IPQUALITYSCORE_ERROR_CONNECTIVITY_TEST)
            return self.set_status(phantom.APP_ERROR)
        if response.status_code != 200:
            self.save_progress(
                f"{consts.IPQUALITYSCORE_SERVER_RETURNED_ERROR_CODE.format(code=response.status_code)}. {consts.IPQUALITYSCORE_MESSAGE_CHECK_CONNECTIVITY}"
            )
            self.save_progress(consts.IPQUALITYSCORE_ERROR_CONNECTIVITY_TEST)
            return self.set_status(phantom.APP_ERROR)

        try:
            result = response.json()
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"Response from server is not a valid JSON {err}")
            self.save_progress("Response from server is not a valid JSON")
            self.save_progress(consts.IPQUALITYSCORE_ERROR_CONNECTIVITY_TEST)
            return self.set_status(phantom.APP_ERROR)

        if result.get("success"):
            self.save_progress(consts.IPQUALITYSCORE_SUCCESS_CONNECTIVITY_TEST)
            return self.set_status(phantom.APP_SUCCESS)

        self.save_progress(consts.IPQUALITYSCORE_ERROR_CONNECTIVITY_TEST)
        return self.set_status(phantom.APP_ERROR)

    def _get_auth_headers(self):
        return {"IPQS-KEY": self.get_config()["apikey"]}

    def create_req_url(self, urltype, param):
        if urltype == "url":
            req_url = consts.IPQUALITYSCORE_API_URL_CHECKER.format(
                url=urllib.parse.quote_plus(param["url"])
            )
        elif urltype == "ip":
            req_url = consts.IPQUALITYSCORE_API_IP_REPUTATION.format(ip=param["ip"])
        elif urltype == "email":
            req_url = consts.IPQUALITYSCORE_API_EMAIL_VALIDATION.format(email=param["email"])
        elif urltype == "phone":
            req_url = consts.IPQUALITYSCORE_API_PHONE_VALIDATION.format(phone=param["phone"])
        elif urltype == "darkwebleak":
            req_url = consts.IPQUALITYSCORE_API_DARKWEBLEAK.format(
                type=param["type"],
                data=urllib.parse.quote_plus(param["value"]),
            )
        else:
            req_url = ""
        # optional parameters
        optional_params = {
            "strictness": param.get("strictness"),
            "user_agent": param.get("user_agent"),
            "user_language": param.get("user_language"),
            "fast": str(param.get("fast", "")).lower(),
            "mobile": str(param.get("mobile", "")).lower(),
            "allow_public_access_points": param.get("allow_public_access_points"),
            "lighter_penalties": param.get("lighter_penalties"),
            "transaction_strictness": param.get("transaction_strictness"),
            "timeout": param.get("timeout"),
            "suggest_domain": param.get("suggest_domain"),
            "abuse_strictness": param.get("abuse_strictness"),
            "country": param.get("country"),
        }
        query_string = "&".join(f"{k}={v}" for k, v in optional_params.items() if v is not None)
        if query_string:
            req_url = f"{req_url}?{query_string}"
        return req_url

    def check_url(self, param):
        action_result = self.add_action_result(ActionResult(dict(param)))
        summary = action_result.update_summary({})

        ret_val, _ = self._validate_integer(
            action_result, param.get("strictness"), consts.STRICTNESS_KEY
        )
        if phantom.is_fail(ret_val):
            return action_result.get_status()

        self.save_progress(consts.IPQUALITYSCORE_MESSAGE_QUERY_URL, query_url=param["url"])
        try:
            req_url = self.create_req_url("url", param)
            query_res = requests.get(
                req_url, headers=self._get_auth_headers()
            )  # nosemgrep: python.requests.best-practice.use-timeout.use-timeout
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"check_url: {err}")
            return action_result.set_status(
                phantom.APP_ERROR,
                f"{consts.IPQUALITYSCORE_SERVER_CONNECTIVITY_ERROR}{err}",
            )

        action_result.add_debug_data({"response_text": query_res.text if query_res else ""})
        self.debug_print(f"status_code {query_res.status_code}")
        if query_res.status_code == 509:
            return action_result.set_status(
                phantom.APP_ERROR, consts.IPQUALITYSCORE_SERVER_ERROR_RATE_LIMIT
            )
        if query_res.status_code != 200:
            return action_result.set_status(
                phantom.APP_ERROR,
                consts.IPQUALITYSCORE_SERVER_RETURNED_ERROR_CODE.format(code=query_res.status_code),
            )
        try:
            result = query_res.json()
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"Response from server is not a valid JSON {err}")
            return action_result.set_status(
                phantom.APP_ERROR, "Response from server is not a valid JSON"
            )

        if "status_code" in result:
            if result["status_code"] == 200:
                status = result["message"]
                action_result.append_to_message(consts.IPQUALITYSCORE_SERVICE_SUCCESS_MESSAGE)
            else:
                status = result["message"]
                action_result.append_to_message("URL is unreachable")
        else:
            return action_result.set_status(
                phantom.APP_ERROR, consts.IPQUALITYSCORE_ERROR_MESSAGE_OBJECT_QUERIED
            )

        try:
            status_summary = {}
            if result["success"] is True:
                status_summary["Message"] = result["message"]
                status_summary["Status_Code"] = result["status_code"]
                status = {}
                for key, val in result.items():
                    status[key] = val
            else:
                status_summary["Message"] = result["message"]
                status_summary["Status_Code"] = result["status_code"]
            summary.update(status_summary)
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            return action_result.set_status(phantom.APP_ERROR, f"Error populating summary {err}")

        action_result.add_data(status)
        return action_result.set_status(phantom.APP_SUCCESS)

    def ip_reputation(self, param):
        action_result = self.add_action_result(ActionResult(dict(param)))
        summary = action_result.update_summary({})

        ret_val, _ = self._validate_integer(
            action_result, param.get("strictness"), consts.STRICTNESS_KEY
        )
        if phantom.is_fail(ret_val):
            return action_result.get_status()

        ret_val, _ = self._validate_integer(
            action_result,
            param.get("transaction_strictness"),
            consts.TRANSACTION_STRICTNESS_KEY,
        )
        if phantom.is_fail(ret_val):
            return action_result.get_status()

        self.save_progress(consts.IPQUALITYSCORE_MESSAGE_QUERY_URL, query_ip=param["ip"])
        try:
            req_url = self.create_req_url("ip", param)
            query_res = requests.get(
                req_url, headers=self._get_auth_headers()
            )  # nosemgrep: python.requests.best-practice.use-timeout.use-timeout
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"ip_reputation: {err}")
            return action_result.set_status(
                phantom.APP_ERROR,
                f"{consts.IPQUALITYSCORE_SERVER_CONNECTIVITY_ERROR}{err}",
            )

        action_result.add_debug_data({"response_text": query_res.text if query_res else ""})
        self.debug_print(f"status_code {query_res.status_code}")
        if query_res.status_code == 509:
            return action_result.set_status(
                phantom.APP_ERROR, consts.IPQUALITYSCORE_SERVER_ERROR_RATE_LIMIT
            )
        if query_res.status_code != 200:
            return action_result.set_status(
                phantom.APP_ERROR,
                consts.IPQUALITYSCORE_SERVER_RETURNED_ERROR_CODE.format(code=query_res.status_code),
            )
        try:
            result = query_res.json()
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"Response from server is not a valid JSON {err}")
            return action_result.set_status(
                phantom.APP_ERROR, "Response from server is not a valid JSON"
            )

        if result.get("success"):
            status = result["message"]
            action_result.append_to_message(consts.IPQUALITYSCORE_SERVICE_SUCCESS_MESSAGE)
        else:
            return action_result.set_status(
                phantom.APP_ERROR, consts.IPQUALITYSCORE_ERROR_MESSAGE_OBJECT_QUERIED
            )

        try:
            status_summary = {}
            if result["success"] is True:
                status_summary["Message"] = result["message"]
                status_summary["Status_Code"] = 200
                status = {}
                for key, val in result.items():
                    status[key] = val
            else:
                status_summary["Message"] = result["message"]
                status_summary["Status_Code"] = 500
            summary.update(status_summary)
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            return action_result.set_status(phantom.APP_ERROR, f"Error populating summary {err}")

        action_result.add_data(status)
        return action_result.set_status(phantom.APP_SUCCESS)

    def email_validation(self, param):
        action_result = self.add_action_result(ActionResult(dict(param)))
        summary = action_result.update_summary({})

        ret_val, _ = self._validate_integer(action_result, param.get("timeout"), consts.TIMEOUT_KEY)
        if phantom.is_fail(ret_val):
            return action_result.get_status()

        ret_val, _ = self._validate_integer(
            action_result, param.get("strictness"), consts.STRICTNESS_KEY
        )
        if phantom.is_fail(ret_val):
            return action_result.get_status()

        ret_val, _ = self._validate_integer(
            action_result, param.get("abuse_strictness"), consts.ABUSE_STRICTNESS_KEY
        )
        if phantom.is_fail(ret_val):
            return action_result.get_status()

        self.save_progress(consts.IPQUALITYSCORE_MESSAGE_QUERY_URL, query_ip=param["email"])
        try:
            req_url = self.create_req_url("email", param)
            query_res = requests.get(
                req_url, headers=self._get_auth_headers()
            )  # nosemgrep: python.requests.best-practice.use-timeout.use-timeout
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"ip_reputation: {err}")
            return action_result.set_status(
                phantom.APP_ERROR,
                f"{consts.IPQUALITYSCORE_SERVER_CONNECTIVITY_ERROR}{err}",
            )

        action_result.add_debug_data({"response_text": query_res.text if query_res else ""})
        self.debug_print(f"status_code {query_res.status_code}")
        if query_res.status_code == 509:
            return action_result.set_status(
                phantom.APP_ERROR, consts.IPQUALITYSCORE_SERVER_ERROR_RATE_LIMIT
            )
        if query_res.status_code != 200:
            return action_result.set_status(
                phantom.APP_ERROR,
                consts.IPQUALITYSCORE_SERVER_RETURNED_ERROR_CODE.format(code=query_res.status_code),
            )
        try:
            result = query_res.json()
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"Response from server is not a valid JSON {err}")
            return action_result.set_status(
                phantom.APP_ERROR, "Response from server is not a valid JSON"
            )

        if result.get("success"):
            status = result["message"]
            action_result.append_to_message(consts.IPQUALITYSCORE_SERVICE_SUCCESS_MESSAGE)
        else:
            return action_result.set_status(
                phantom.APP_ERROR, consts.IPQUALITYSCORE_ERROR_MESSAGE_OBJECT_QUERIED
            )
        try:
            status_summary = {}
            if result["success"] is True:
                status_summary["Message"] = result["message"]
                status_summary["Status_Code"] = 200
                status = result.copy()
            else:
                status_summary["Message"] = result["message"]
                status_summary["Status_Code"] = 500
            summary.update(status_summary)
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            return action_result.set_status(phantom.APP_ERROR, f"Error populating summary {err}")

        action_result.add_data(status)
        return action_result.set_status(phantom.APP_SUCCESS)

    def phone_validation(self, param):
        action_result = self.add_action_result(ActionResult(dict(param)))
        summary = action_result.update_summary({})

        ret_val, _ = self._validate_integer(
            action_result, param.get("strictness"), consts.STRICTNESS_KEY
        )
        if phantom.is_fail(ret_val):
            return action_result.get_status()

        self.save_progress(consts.IPQUALITYSCORE_MESSAGE_QUERY_URL, query_ip=param["phone"])
        try:
            req_url = self.create_req_url("phone", param)
            query_res = requests.get(
                req_url, headers=self._get_auth_headers()
            )  # nosemgrep: python.requests.best-practice.use-timeout.use-timeout
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"phone_validation: {err}")
            return action_result.set_status(
                phantom.APP_ERROR,
                f"{consts.IPQUALITYSCORE_SERVER_CONNECTIVITY_ERROR}{err}",
            )

        action_result.add_debug_data({"response_text": query_res.text if query_res else ""})
        self.debug_print(f"status_code {query_res.status_code}")
        if query_res.status_code == 509:
            return action_result.set_status(
                phantom.APP_ERROR, consts.IPQUALITYSCORE_SERVER_ERROR_RATE_LIMIT
            )
        if query_res.status_code != 200:
            return action_result.set_status(
                phantom.APP_ERROR,
                consts.IPQUALITYSCORE_SERVER_RETURNED_ERROR_CODE.format(code=query_res.status_code),
            )
        try:
            result = query_res.json()
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"Response from server is not a valid JSON {err}")
            return action_result.set_status(
                phantom.APP_ERROR, "Response from server is not a valid JSON"
            )

        if result.get("success"):
            status = result["message"]
            action_result.append_to_message(consts.IPQUALITYSCORE_SERVICE_SUCCESS_MESSAGE)
        else:
            return action_result.set_status(
                phantom.APP_ERROR, consts.IPQUALITYSCORE_ERROR_MESSAGE_OBJECT_QUERIED
            )
        try:
            status_summary = {}
            if result["success"] is True:
                status_summary["Message"] = result["message"]
                status_summary["Status_Code"] = 200
                status = result.copy()
            else:
                status_summary["Message"] = result["message"]
                status_summary["Status_Code"] = 500
            summary.update(status_summary)
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            return action_result.set_status(phantom.APP_ERROR, f"Error populating summary {err}")

        action_result.add_data(status)
        return action_result.set_status(phantom.APP_SUCCESS)

    def darkwebleak(self, param):
        action_result = self.add_action_result(ActionResult(dict(param)))
        summary = action_result.update_summary({})

        if param.get("type") == "email":
            ret_val, _ = self._validate_email(action_result, param.get("value"))
            if phantom.is_fail(ret_val):
                return action_result.get_status()

        self.save_progress(consts.IPQUALITYSCORE_MESSAGE_QUERY_URL, query_ip=param["type"])
        try:
            req_url = self.create_req_url("darkwebleak", param)
            query_res = requests.get(
                req_url, headers=self._get_auth_headers()
            )  # nosemgrep: python.requests.best-practice.use-timeout.use-timeout
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"darkwebleak_api: {err}")
            return action_result.set_status(
                phantom.APP_ERROR,
                f"{consts.IPQUALITYSCORE_SERVER_CONNECTIVITY_ERROR}{err}",
            )

        action_result.add_debug_data({"response_text": query_res.text if query_res else ""})
        self.debug_print(f"status_code {query_res.status_code}")
        if query_res.status_code == 509:
            return action_result.set_status(
                phantom.APP_ERROR, consts.IPQUALITYSCORE_SERVER_ERROR_RATE_LIMIT
            )
        if query_res.status_code != 200:
            return action_result.set_status(
                phantom.APP_ERROR,
                consts.IPQUALITYSCORE_SERVER_RETURNED_ERROR_CODE.format(code=query_res.status_code),
            )
        try:
            result = query_res.json()
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            self.debug_print(f"Response from server is not a valid JSON {err}")
            return action_result.set_status(
                phantom.APP_ERROR, "Response from server is not a valid JSON"
            )

        if result.get("success"):
            status = result["message"]
            action_result.append_to_message(consts.IPQUALITYSCORE_SERVICE_SUCCESS_MESSAGE)
        else:
            return action_result.set_status(
                phantom.APP_ERROR, consts.IPQUALITYSCORE_ERROR_MESSAGE_OBJECT_QUERIED
            )
        try:
            status_summary = {}
            if result["success"] is True:
                status_summary["Message"] = result["message"]
                status_summary["Status_Code"] = 200
                status = result.copy()
            else:
                status_summary["Message"] = result["message"]
                status_summary["Status_Code"] = 500
            summary.update(status_summary)
        except Exception as e:
            err = self._get_error_message_from_exception(e)
            return action_result.set_status(phantom.APP_ERROR, f"Error populating summary {err}")

        action_result.add_data(status)
        return action_result.set_status(phantom.APP_SUCCESS)


if __name__ == "__main__":
    import argparse
    import sys

    import pudb

    pudb.set_trace()

    argparser = argparse.ArgumentParser()

    argparser.add_argument("input_test_json", help="Input Test JSON file")
    argparser.add_argument("-u", "--username", help="username", required=False)
    argparser.add_argument("-p", "--password", help="password", required=False)
    argparser.add_argument(
        "-v",
        "--verify",
        action="store_true",
        help="verify",
        required=False,
        default=False,
    )

    args = argparser.parse_args()
    session_id = None

    username = args.username
    password = args.password
    verify = args.verify

    if username is not None and password is None:
        # User specified a username but not a password, so ask
        import getpass

        password = getpass.getpass("Password: ")

    if username and password:
        try:
            print("Accessing the Login page")
            r = requests.get(
                BaseConnector._get_phantom_base_url() + "login",
                verify=verify,
                timeout=consts.IPQUALITYSCORE_DEFAULT_TIMEOUT,
            )
            csrftoken = r.cookies["csrftoken"]

            data = dict()
            data["username"] = username
            data["password"] = password
            data["csrfmiddlewaretoken"] = csrftoken

            headers = dict()
            headers["Cookie"] = "csrftoken=" + csrftoken
            headers["Referer"] = BaseConnector._get_phantom_base_url()

            print("Logging into Platform to get the session id")
            r2 = requests.post(
                BaseConnector._get_phantom_base_url(),
                verify=verify,
                data=data,
                headers=headers,
                timeout=consts.IPQUALITYSCORE_DEFAULT_TIMEOUT,
            )
            session_id = r2.cookies["sessionid"]
        except Exception as e:
            print("Unable to get session id from the platform. Error: " + str(e))
            sys.exit(1)

    if len(sys.argv) < 2:
        print("No test json specified as input")
        sys.exit(0)

    with open(args.input_test_json) as f:
        in_json = f.read()
        in_json = json.loads(in_json)
        print(json.dumps(in_json, indent=4))

        connector = IpqualityscoreConnector()
        connector.print_progress_message = True

        if session_id is not None:
            in_json["user_session_token"] = session_id

        ret_val = connector._handle_action(json.dumps(in_json), None)
        print(json.dumps(json.loads(ret_val), indent=4))

    sys.exit(0)
