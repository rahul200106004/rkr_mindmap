from pydantic import BaseModel, Field
from typing import List
from datetime import datetime


class KBArticleBaseInfo(BaseModel):
    sys_id: str = Field(default=None, description="System identifier")
    sys_updated_on: str = Field(default=None, description="Last time article updated")
    sys_updated_on_date: datetime | None = Field(
        default=None, description="Last time article updated"
    )

    def __try_parse_date(self, input: str):
        try:
            return datetime.strptime(input, "%Y-%m-%d %H:%M:%S")
        except:
            return None

    def parse_dates(self):
        self.sys_updated_on_date = self.__try_parse_date(self.sys_updated_on)


class KBArticleInfo(BaseModel):
    sys_id: str = Field(default=None, description="System identifier")
    text: str = Field(default=None, description="KB article text")
    number: str = Field(default=None, description="KB article number")
    language: str = Field(default=None, description="KB article number")
    article_id: str = Field(default=None, description="Article identifier")
    short_description: str = Field(
        default=None, description="Article short description"
    )


class KBArticleBaseInfoResponse(BaseModel):
    result: List[KBArticleBaseInfo] | None = Field(
        default=None, description="KB Article Infos"
    )

    def parse_dates(self):
        if self.result:
            for x in self.result:
                x.parse_dates()


class KBArticleInfoResponse(BaseModel):
    result: List[KBArticleInfo] | None = Field(
        default=None, description="KB Article Infos"
    )